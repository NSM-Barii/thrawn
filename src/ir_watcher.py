# THIS MODULE WILL WATCH THE NIR CAMERAS FOR FLOCK'S PULSED IR ILLUMINATOR
#
# HOW THE DETECTOR WORKS
#   1. NEW SPOTS  — compare each frame to the background, find spots that just got brighter
#   2. GOES DARK  — a Flock pulse is only 20ms, so a real one goes dark again almost right away
#   3. TRACK      — follow the same flashing spot frame to frame, even if it moves a little
#   4. RHYTHM     — Flock flashes every 100ms like a metronome, so the gaps must be ~100ms and steady
#   5. ALERT      — ALERT_PULSES on-beat pulses = Flock
#
# EVERY NUMBER IT USES LIVES IN settings.py


# ETC IMPORTS
import time, threading, queue
from datetime import datetime
from pathlib import Path
import numpy as np
import cv2


# NSM IMPORTS
from cam_controller import Cameras
from vars import Variables
from database import TTS
from settings import (CAMERA_USB_IDS, MAX_FAILS, RETRY_S, DOWNSCALE, BG_ALPHA, DIFF_THRESH, MAX_SPOTS, OFF_WINDOW, OFF_FRAC,
                      TRACK_RADIUS, MIN_HZ, MAX_HZ, EVENT_GAP, CONFIRM_TRAIN, FLOCK_GAP_MS, ALIAS_GAP_MS, FLOCK_FRAC,
                      JITTER_MAX, MAX_STRAYS, ALERT_PULSES, SIGHTING_GAP, FPS_CHECK_F, FPS, RECORD_DIR, RECORD_CODEC, RECORD_QUEUE)


# CONSTANTS
console = Variables.console
WINDOW  = "Thrawn"



"""
- Note from me!

I USUALLY HAND WRITE ALL MY CODE MANUALLY, BUT WITH THIS CODE PERTAINING TO COMPUTER VISION PROGRAMMING THAT IS OUTSIDE MY REALM OF EXPERIENCE,
I WILL SLOWLY BUT SURELY BE REWRITING ALONG WITH UPDATING AND IMPROVING THE CODE THAT IS WRITTEN WITH THE HELP OF AI THAT IS IN THIS MODULE/FILE ONLY 


"""



class Track():
    """This class will hold one light source's pulse train — a Flock, or junk we watch until it proves itself"""


    def __init__(self, ts, xy):
        """This method will start a track at its first pulse"""


        self.train     = [ts]        # timestamp of every on-beat pulse
        self.xy        = xy          # where the last pulse landed
        self.strays    = 0           # flashes that hit this spot off-beat
        self.confirmed = None        # None / "direct" / "alias"


    def rate(self):
        """This method will return the pulse rate (Hz) over the whole train"""


        if len(self.train) < 2: return 0.0

        span = self.train[-1] - self.train[0]
        if span <= 0: return 0.0

        return round((len(self.train) - 1) / span, 2)


    def distance(self, xy):
        """This method will return how far (px) a pulse landed from this track's last pulse"""


        return np.hypot(xy[0] - self.xy[0], xy[1] - self.xy[1])


    def timing(self):
        """This method will return 'direct' if the gaps look like Flock's 100ms, 'alias' if every other pulse (~200ms), else None"""


        # Flock is dark between pulses — too many off-beat flashes = flickering junk
        if self.strays > MAX_STRAYS * len(self.train): return None

        gaps = np.diff(self.train) * 1000

        if self._on_beat(gaps, FLOCK_GAP_MS): return "direct"
        if self._on_beat(gaps, ALIAS_GAP_MS): return "alias"

        return None


    @staticmethod
    def _on_beat(gaps, band):
        """This method will check if enough gaps land in the band, and land there steadily"""


        lo, hi = band
        good   = (gaps >= lo) & (gaps <= hi)

        if good.sum()  < CONFIRM_TRAIN: return False      # not enough gaps in the band
        if good.mean() < FLOCK_FRAC:    return False      # too many gaps outside it

        jitter = gaps[good].std() / gaps[good].mean()     # Flock is a metronome, junk is ragged

        return jitter <= JITTER_MAX




class IR_Detector():
    """This class will turn frames into flashes + Flock events. One per camera, so each keeps its own state"""


    def __init__(self):
        """This method will set up an empty detector"""


        self.bg        = None        # background brightness — slow running average of the frames
        self.prev_lit  = None        # last frame's lit pixels
        self.pending   = []          # [(ts, info, mask)] — spots waiting to go dark
        self.tracks    = []          # [Track] — flashing spots being followed
        self.flashes   = 0           # confirmed pulses this session
        self.events    = 0           # Flock sightings this session
        self.sighting  = None        # {"pulses": [ts...], "xy", "aliased", "alerted"} while a Flock is firing


    def process(self, ts, gray):
        """This method will run one grayscale frame (+ its timestamp in seconds) through every step. Returns [(kind, info)]"""


        frame = self._downscale(gray)

        if self.bg is None: self.bg = frame; return []

        out = self._expire(ts)

        diff, lit, new_lit = self._compare(frame)

        out += self._check_pending(ts, lit)             # step 2
        self._find_spots(ts, diff, new_lit)             # step 1 — they get checked next frame

        return out


    @staticmethod
    def _downscale(gray):
        """This method will block-average the frame DOWNSCALE x DOWNSCALE — cheap blur, kills single-pixel sensor noise"""


        h = (gray.shape[0] // DOWNSCALE) * DOWNSCALE
        w = (gray.shape[1] // DOWNSCALE) * DOWNSCALE

        blocks = gray[:h, :w].reshape(h // DOWNSCALE, DOWNSCALE, w // DOWNSCALE, DOWNSCALE)

        return blocks.mean(axis=(1, 3), dtype=np.float32)


    def _compare(self, frame):
        """This method will find what jumped above the background, then let the background catch up a little"""


        diff     = frame - self.bg
        self.bg += BG_ALPHA * diff

        lit = diff > DIFF_THRESH

        # Only pixels that JUST turned on. Steady lights (headlights, streetlights) stay lit
        # and don't re-trigger, so they can't hide a flash somewhere else in frame
        new_lit = lit if self.prev_lit is None else lit & ~self.prev_lit

        self.prev_lit = lit

        return diff, lit, new_lit


    def _check_pending(self, ts, lit):
        """This method will check last frames' spots — real pulses go dark again fast, motion / lights left on don't"""


        out     = []
        waiting = []

        for p_ts, p_info, p_mask in self.pending:

            still_lit = float(lit[p_mask].mean())

            if still_lit < OFF_FRAC:
                # went dark -> real pulse
                self.flashes += 1
                p_info["n"]   = self.flashes
                out          += self._pulse(p_ts, p_info)

            elif ts - p_ts < OFF_WINDOW:
                # still lit, but it has until OFF_WINDOW to go dark
                waiting.append((p_ts, p_info, p_mask))

            # else: stayed lit too long -> not a pulse, dropped

        self.pending = waiting

        return out


    def _find_spots(self, ts, diff, new_lit):
        """This method will turn the just-lit pixels into spots (brightest MAX_SPOTS) and add them to pending"""


        if not new_lit.any(): return

        count, labels, stats, cents = cv2.connectedComponentsWithStats(new_lit.astype(np.uint8), connectivity=8)

        # brightest pixel of each spot (label 0 = background), then the MAX_SPOTS brightest spots
        peaks = np.zeros(count, np.float32)
        np.maximum.at(peaks, labels[new_lit], diff[new_lit])
        spots = np.argsort(-peaks[1:], kind="stable")[:MAX_SPOTS] + 1

        for i in spots:

            mask = labels == i

            # same pulse still lit from last frame
            if any((mask & m).any() for _, _, m in self.pending): continue

            info = {
                "pixels": int(stats[i, cv2.CC_STAT_AREA]) * DOWNSCALE * DOWNSCALE,
                "peak":   int(peaks[i]),
                "xy":     (int(cents[i][0] * DOWNSCALE), int(cents[i][1] * DOWNSCALE)),
            }

            self.pending.append((ts, info, mask))


    def _pulse(self, ts, info):
        """This method will add one real pulse to its track (step 3), then check the track's rhythm (step 4)"""


        out = []
        xy  = info["xy"]
        tr  = self._nearest_track(xy)

        if tr is None: tr = self._new_track(ts, xy)

        else:

            interval            = ts - tr.train[-1]
            info["interval_ms"] = round(interval * 1000)

            if interval < 1 / MAX_HZ:
                # too soon — stray light between pulses. Shown, but kept out of the train
                tr.strays      += 1
                info["rate_hz"] = tr.rate()
                return out + [("flash", info)]

            if interval > 1 / MIN_HZ:
                # gap too long — this source starts over
                self.tracks.remove(tr)
                tr = self._new_track(ts, xy)

            else:
                tr.train.append(ts)
                tr.xy = xy

        info["rate_hz"] = tr.rate()
        out.append(("flash", info))

        if not tr.confirmed and len(tr.train) - 1 >= CONFIRM_TRAIN: tr.confirmed = tr.timing()
        if tr.confirmed: out += self._sight(ts, tr)

        return out


    def _nearest_track(self, xy):
        """This method will return the closest track within TRACK_RADIUS of a pulse, or None"""


        nearest = None

        for t in self.tracks:

            d = t.distance(xy)

            if d > TRACK_RADIUS: continue                                  # too far away to be the same light
            if nearest is None or d < nearest.distance(xy): nearest = t

        return nearest


    def _new_track(self, ts, xy):
        """This method will start a new track and start following it"""


        tr = Track(ts, xy)
        self.tracks.append(tr)

        return tr


    def _sight(self, ts, tr):
        """This method will open or extend the sighting for a confirmed track (step 5). Returns event_start at ALERT_PULSES"""


        if self.sighting is None:
            # seeded with the confirming track's pulses, so the alert needs ALERT_PULSES total — not that many more
            self.sighting = {"pulses": list(tr.train), "xy": tr.xy, "aliased": tr.confirmed == "alias", "alerted": False}

        else:
            # pulses from any confirmed track — on-beat only, so glints / reflections of the same pulse count once
            sg = self.sighting
            if ts - sg["pulses"][-1] >= FLOCK_GAP_MS[0] / 1000: sg["pulses"].append(ts)
            if tr.confirmed == "direct": sg["aliased"] = False; sg["xy"] = tr.xy

        sg = self.sighting

        if sg["alerted"]:                    return []
        if len(sg["pulses"]) < ALERT_PULSES: return []

        sg["alerted"] = True
        self.events  += 1

        return [("event_start", {"rate_hz": tr.rate(), "pulses": len(sg["pulses"]), "xy": sg["xy"], "aliased": sg["aliased"]})]


    def _expire(self, ts):
        """This method will drop tracks that go silent, and close the sighting once the Flock stops pulsing"""


        # keep only the tracks that pulsed within the last EVENT_GAP seconds
        self.tracks = [t for t in self.tracks if ts - t.train[-1] <= EVENT_GAP]

        sg = self.sighting

        # no sighting open, or the Flock is still pulsing -> nothing to report yet
        if not sg or ts - sg["pulses"][-1] <= SIGHTING_GAP:
            return []

        # the Flock went quiet for SIGHTING_GAP seconds -> close the sighting
        self.sighting = None

        pulses = sg["pulses"]                # timestamp (seconds) of every pulse, e.g. [12.00, 12.10, 12.20, 12.40]

        # did it last long enough to alert, or was it just a short blip?
        kind = "event_end" if sg["alerted"] else "blip"

        # how fast it blinked. Uses the median gap so one missed pulse doesn't drag the rate down
        rate_hz = round(1 / np.median(np.diff(pulses)), 2) if len(pulses) > 1 else 0.0

        info = {
            "pulses":   len(pulses),                         # how many pulses total
            "rate_hz":  rate_hz,                             # ~10.0 for a Flock
            "duration": round(pulses[-1] - pulses[0], 2),    # seconds from first pulse to last
        }

        return [(kind, info)]





class Recorder():
    """This class will save one camera's raw frames to a video file (-r). The camera thread only drops frames in a queue — a second thread does the saving, so a slow disk can never make the detector miss a Flock pulse"""


    def __init__(self, tag):
        """This method will pick the file name and start the saving thread"""


        RECORD_DIR.mkdir(parents=True, exist_ok=True)

        stamp        = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.path    = RECORD_DIR / f"{tag}_{stamp}.avi"     # "front_2026-12-19_21-30-00.avi"
        self.queue   = queue.Queue(maxsize=RECORD_QUEUE)    # capped — a stuck disk can't eat all the RAM
        self.saved   = 0
        self.skipped = 0                                    # frames not saved because the disk fell behind

        self.thread  = threading.Thread(target=self._save, daemon=True)
        self.thread.start()


    def add(self, gray):
        """This method will hand one frame to the recorder — never waits. Queue full = skip this frame"""


        try:               self.queue.put_nowait(gray)
        except queue.Full: self.skipped += 1


    def _save(self):
        """This method will be the saving thread — write frames until close() sends None"""


        # -ir <file>
        codec  = cv2.VideoWriter_fourcc(*RECORD_CODEC)
        writer = cv2.VideoWriter(str(self.path), codec, FPS, (640, 480), False)     # False = grayscale

        while True:

            gray = self.queue.get()
            if gray is None: break       # <-- CLOSE WAS CALLED

            writer.write(gray)
            self.saved += 1

        writer.release()


    def close(self):
        """This method will save whatever is left in the queue, then close the file"""


        self.queue.put(None)
        self.thread.join(timeout=10)





# A SEPERATE OBJECT OF HOLDS PER CAM SETTINGS
class Cam():
    """This class will hold one camera in the run — its own detector + fps. Pinned to its USB port, since identical
    Arducams all share serial SN0001 and a replug can renumber /dev/videoN — the port is the only stable name"""


    def __init__(self, source, name, port):
        """This method will set up one camera"""


        self.source   = source
        self.name     = name
        self.port     = port
        self.tag      = Cameras.role_of(port) if port != "?" else Path(str(source)).name     
        self.detector = IR_Detector()
        self.view     = None        
        self.live     = False    
        self.fps      = 0.0
        self.frames   = 0        
        self.drops    = 0
        self.recorder = Recorder(self.tag) if Variables.record and port != "?" else None     # a video file doesn't need re-recording





class IR_Watcher():
    """This class will run every NIR camera at once (one thread each), show them, and print flashes + Flock alerts"""


    cams    = []        
    threads = []
    show    = True      





    @classmethod
    def _handle(cls, cam, kind, info):
        """This method will print (and speak) one thing the detector found"""


        # ONE PULSE
        if kind == "flash":

            stamp    = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            interval = f"{info['interval_ms']}ms" if "interval_ms" in info else "--"

            console.print(
                f"[bold magenta][IR {cam.tag}][/bold magenta] [bold yellow]#{info['n']}[/bold yellow]"
                f"  {stamp}  [bold green]rate:[/bold green] {info['rate_hz']}Hz"
                f"  [bold green]gap:[/bold green] {interval}"
                f"  [bold green]px:[/bold green] {info['pixels']}  [bold green]peak:[/bold green] {info['peak']}"
                f"  [bold green]@[/bold green] {info['xy']}"
            )

        # FLOCK ALERT
        elif kind == "event_start":

            label = "POSSIBLE FLOCK IR (half-rate alias, weaker)" if info["aliased"] else "FLOCK IR PATTERN"

            TTS.speak(f"Possible Flock camera, {cam.tag}." if info["aliased"] else f"Flock camera detected, {cam.tag}.")
            console.print(f"\n[bold red][!] {label} on cam {cam.tag}:[/bold red] [bold yellow]{info['rate_hz']}Hz after {info['pulses']} pulses @ {info['xy']}\n")

        # SHORT 10HZ RUN THAT NEVER REACHED ALERT_PULSES
        elif kind == "blip":
            console.print(f"[dim][IR {cam.tag}] short 10Hz blip — {info['pulses']} pulses, {info['duration']}s (under {ALERT_PULSES}, not alerted)")

        # FLOCK SIGHTING OVER
        elif kind == "event_end":
            console.print(f"[bold red][-] IR event over on cam {cam.tag}:[bold yellow] {info['pulses']} pulses, {info['rate_hz']}Hz, {info['duration']}s\n")



    # ---------- WINDOW ----------


    @classmethod
    def _draw(cls, cam, gray, flashes):
        """This method will draw what the detector sees: yellow = spot being watched, red = Flock pattern, green = flash this frame"""


        img  = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        det  = cam.detector
        font = cv2.FONT_HERSHEY_SIMPLEX

        # TRACKS
        for tr in det.tracks:
            color = (0, 0, 255) if tr.confirmed else (0, 255, 255)
            cv2.circle(img, tr.xy, 18 if tr.confirmed else 10, color, 2)
            cv2.putText(img, f"{tr.rate()}Hz x{len(tr.train)}", (tr.xy[0] + 14, tr.xy[1] - 14), font, 0.45, color, 1)

        # FLASHES THIS FRAME
        for info in flashes: cv2.circle(img, info["xy"], 5, (0, 255, 0), -1)

        # ALERT
        if det.sighting and det.sighting["alerted"]:
            cv2.putText(img, "FLOCK IR", (10, 470), font, 1.4, (0, 0, 255), 3)

        # STATUS
        hud = f"[{cam.tag}] {cam.fps:.1f}fps  flashes {det.flashes}  flock {det.events}   q = quit"
        cv2.putText(img, hud, (10, 24), font, 0.6, (0, 255, 0) if cam.fps >= 25 else (0, 0, 255), 2)

        return img


    @classmethod
    def _tile(cls):
        """This method will put every camera's view side by side — a camera that's down shows NO SIGNAL"""


        tiles = []

        for cam in cls.cams:

            img = cam.view.copy() if cam.view is not None else np.zeros((480, 640, 3), np.uint8)

            if not cam.live:
                cv2.putText(img, f"[{cam.tag}] NO SIGNAL", (150, 250), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

            tiles.append(img)

        return np.hstack(tiles)



    # ---------- CAMERA THREADS ----------


    @classmethod
    def _run_camera(cls, cam, grab):
        """This method will read + detect until the camera drops or the run ends"""


        t_last, fails, cam.fps = time.monotonic(), 0, 0.0

        while Variables.BACKGROUND:

            try: ts, gray = grab(); fails = 0
            except RuntimeError:
                fails += 1
                if fails >= MAX_FAILS: raise
                continue

            cam.frames += 1
            out         = cam.detector.process(ts, gray)

            if cam.recorder: cam.recorder.add(gray)

            for kind, info in out: cls._handle(cam, kind, info)

            # fps from this camera's own frame gaps — so time spent opening / reconnecting doesn't drag it down
            now     = time.monotonic()
            cam.fps = 0.9 * cam.fps + 0.1 / max(now - t_last, 1e-3)
            t_last  = now

            if cls.show: cam.view = cls._draw(cam, gray, [info for kind, info in out if kind == "flash"])

            # under ~25fps the timing is garbage and detection will be unreliable
            if cam.frames == FPS_CHECK_F:
                color = "bold green" if cam.fps >= 25 else "bold red"
                console.print(f"[{color}][+] IR camera {cam.tag} real fps:[bold yellow] {cam.fps:.1f}")


    @classmethod
    def _connect(cls, cam, is_file):
        """This method will (re)open a camera by its port. Returns (grab, close), or None if it can't"""


        try:
            source      = Cameras.locate(cam)
            grab, close = Cameras.grabber(source, is_file)

        except Exception as e:
            console.print(f"[bold red][!] IR camera {cam.tag} error:[bold yellow] {e}[bold red] — retrying in {RETRY_S}s")
            return None

        cam.source = source
        cam.live   = True

        console.print(f"[bold green][+] IR_Watcher on cam[bold yellow] {cam.tag}[bold green] — {cam.name} ({source})")

        return grab, close


    @classmethod
    def _loop(cls, cam):
        """This method will be one camera's thread — if it drops (USB glitch, cable bump) it reconnects instead of ending the run"""


        is_file = Path(str(cam.source)).is_file()       

        while Variables.BACKGROUND:

            stream = cls._connect(cam, is_file)

            if stream is None:
                if is_file: return
                time.sleep(RETRY_S); continue

            grab, close = stream

            try: cls._run_camera(cam, grab)

            except Exception as e:

                if is_file: return

                cam.drops += 1
                console.print(f"[bold red][!] IR camera {cam.tag} dropped (#{cam.drops}):[bold yellow] {e}[bold red] — reconnecting in {RETRY_S}s")
                time.sleep(RETRY_S)

            finally: close(); cam.live = False





    @classmethod
    def ui(cls):
        """This method will run the window on the main thread (OpenCV wants that) until 'q' / ctrl-c / every camera ends"""


        try: cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
        except cv2.error:
            cls.show = False
            console.print("[bold red][!] No window — run: pip uninstall -y opencv-python-headless && pip install opencv-python")

        try:

            while any(t.is_alive() for t in cls.threads):

                if not cls.show: time.sleep(0.2); continue

                cv2.imshow(WINDOW, cls._tile())
                if cv2.waitKey(15) & 0xFF == ord("q"): break

        except KeyboardInterrupt: pass

        cls.stop()
        if cls.show: cv2.destroyAllWindows()


    @classmethod
    def stop(cls):
        """This method will end every camera thread, then print what each one saw"""


        Variables.BACKGROUND = False
        for t in cls.threads: t.join(timeout=3)

        for c in cls.cams:
            console.print(f"[bold red][-] Killed -->[bold yellow] cam {c.tag}  ({c.frames} frames, {c.detector.flashes} flashes, "
                          f"{c.detector.events} flock IR events, {c.drops} camera drops)")

            if c.recorder:
                c.recorder.close()
                console.print(f"[bold green][+] Saved -->[bold yellow] {c.recorder.path}  ({c.recorder.saved} frames, {c.recorder.skipped} skipped)")



    # ---------- RUN LOGIC BELOW ----------

    @classmethod
    def _no_cameras(cls):
        """This method will explain what to do when no NIR camera is plugged in"""


        vids = ", ".join(f"{v:04x}:{p:04x}" for v, p in CAMERA_USB_IDS)
        console.print(f"[bold red][!] No NIR cameras plugged in (looking for USB ID {vids}). Seen instead:")

        for src, name, model, port in Cameras.find_all(): console.print(f"    port {port:<6} {src:<12} {name}")

        console.print("[bold red]    Pass one directly (-ir /dev/videoN) or add its USB ID (lsusb) to CAMERA_USB_IDS in settings.py")


    @classmethod
    def main(cls):
        """This method will find the cameras and start one watcher thread per camera. False if there's nothing to watch"""


        cls.cams = [Cam(source, name, port) for source, name, port in Cameras.pick(Variables.ir)]
        if not cls.cams: cls._no_cameras(); return False

        names = []

        for c in cls.cams:
            if c.port == "?": names.append(c.tag)                  # video file — no port
            else:             names.append(f"{c.tag} ({c.port})")  # "front (5.1)"

        console.print(f"[bold green][+] Watching {len(cls.cams)} camera(s):[bold yellow] {', '.join(names)}")

        if Variables.record: console.print(f"[bold green][+] Recording to:[bold yellow] {RECORD_DIR}")

        if Variables.tts: TTS.init(); TTS.speak("IR wardriving online.")

        cls.threads = [threading.Thread(target=cls._loop, args=(cam,), daemon=True) for cam in cls.cams]
        for t in cls.threads: t.start()

        return True