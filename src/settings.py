# THIS MODULE WILL HOUSE EVERY IR TUNING CONSTANT — CHANGE NUMBERS HERE, NOWHERE ELSE OR YOU WILL BREAK MODULAR CONSISTENCY

"""

PULL REQUESTS ARE WELCOMED AND ENCOURAGED AS I HAVE VERY LIMITED TIME TO WORK ON THIS PROGRAM.

With that being said I will be contributing to this program whenever I can along with doing deeper and  more research off which I will have (for the most part) 
Centralized in here.

I created the 3D Enclosure myself took about a week of work inbetween me working on my main project // LOL.

STL files will be open sourced along with future updated to said files/model.

The links for the IR Cameras will also be shared:

    - Amazon link: https://www.amazon.com/dp/B0829HZ3Q7
    - Amazon Title: Arducam 1080P Day & Night Vision USB Camera for Computer, 2MP Automatic IR-Cut Switching All-Day Image USB2.0 Webcam Board with IR LEDs for Windows, Linux, Android and Mac OS 
    - Amazon Description:  Day/Night Vision: IR-CUT Filter switched in and out automatically based on light condition (only visible light during the daylight and infrared sensitivity during the night with 850 IR LEDs on)
        HD Resolution: This camera adopts 2MP OV2710 sensor for sharp image, Max. resolution: 1920*1080
        High Frame Rates: 30fps@320*240, 352*288, 640*480, 800*600, 1024*768, 1280*720, 1280*960, 1280*1024, 1920*1080; YUY2 30fps@320*240 15fps@640*480 20fps@800*600 10fps@1024*768, 1280*720; 5fps@1280*960,1280*1024,1920*1080; High speed USB 2.0 interface.
        Plug&Play: UVC-compliant, just connect the camera to PC, laptop, Android device or Raspberry Pi with the USB cable without extra drivers to be installed.
        Applications: this mini 38mmx38mm camera board can be installed in most hidden and narrow position for a home surveillance system, wildlife photography, dashcam, baby camera, etc. 

        

Contributions

If you decided to use and or buy your own IR cameras and want to use it with this program, add the manufacturers USB ID to line 41. 
    - Feel free to submit a pull request if you do get external cameras relative to the ones provided by default working.





# THE BELOW WILL HOUSE INFORMATION THAT HELPED FIND INFO FOR IR DETECTION

#
# Flock LPR cameras strobe 850nm IR at ~10Hz (20ms on / 80ms off) in ~5s bursts when triggered. Full write-up: docs/ir.md
# Refs: https://github.com/Noflock/Flock-IR-Detection   https://github.com/valleytechsolutions/Flock-Noir
#
# CAMERA REQUIREMENTS (read this or it won't work):
#   - Must see 850nm: IR-cut-removed / night-mode camera. A THERMAL (LWIR) camera CANNOT see this light.
#   - Fixed frame rate >= 30fps (Nyquist for 10Hz is 20fps, 30 gives headroom). 60fps is better.
#   - Exposure >= ~15ms at 30fps, otherwise a 20ms pulse can land in the gap between exposures and get missed.
#   - Mounted rigid — a handheld camera turns shake into fake flashes (car-test-2). Check window tint with a TV remote.
#   - Point it BACKWARD — Flock shoots rear plates, so it's staring at your back when it strobes.
#   - Arducam OV2710 day/night USB cam: tape over the photoresistor (forces IR-cut OUT) AND the 6 onboard IR LEDs.


"""

# ETC IMPORTS
from pathlib import Path




# CAMERA
FPS            = 30                     # Arducam OV2710 hardware cap over UVC
EXPOSURE_US    = 30000                  # ~full frame time so no pulse falls between exposures
CAMERA_USB_IDS = [(0x0C45, 0x6366)]     # NIR cameras "-ir arducam" picks up automatically, by USB vendor/product ID (lsusb)
                                        # 0c45:6366 = Arducam OV2710 day/night. Using a different NIR camera? add its ID here
MAX_FAILS      = 5                      # failed reads in a row before the camera counts as dropped — one bad USB frame shouldn't kill a run
RETRY_S        = 2                      # s between reconnect attempts


# STEP 1 — NEW SPOTS (what just got brighter than the background)
DOWNSCALE      = 4                      # block-average NxN pixels — cheap blur + speed on the Pi 5
BG_ALPHA       = 0.05                   # how fast the background baseline adapts (EMA)
DIFF_THRESH    = 40                     # brightness jump (0-255) above baseline for a pixel to count as "lit" — noise floor measured ~4
MAX_SPOTS      = 5                      # max new spots tracked per frame (brightest first)


# STEP 2 — GOES DARK (a real Flock pulse is only 20ms long)
OFF_WINDOW     = 0.05                   # s — a real pulse goes dark again within this (20ms on + exposure). Motion / lights left on don't
OFF_FRAC       = 0.5                    # pulse counts as "off" once under this share of its pixels are still lit


# STEP 3 — TRACK (follow the same flashing spot)
TRACK_RADIUS   = 60                     # px — a pulse must land this close to a track's last pulse to join it. Flock 10-20m out at 30mph moves ~25-45px/pulse
MIN_HZ         = 4                      # valid pulse rate window — 4 not 5 so half-rate aliases (~200ms gaps) keep the train alive
MAX_HZ         = 15
EVENT_GAP      = 1.0                    # s without a pulse = track over


# STEP 4 — RHYTHM (Flock flashes every 100ms like a metronome)
CONFIRM_TRAIN  = 4                      # in-band intervals before we call it Flock
FLOCK_GAP_MS   = (85, 118)              # Flock pulses are 100ms apart — at 30fps that's ~3 frames
ALIAS_GAP_MS   = (185, 220)             # short exposure can drop every other pulse — 10Hz then shows as ~5Hz (5 frames @25fps, 6 @30fps)
FLOCK_FRAC     = 0.75                   # share of track gaps that must land in FLOCK_GAP_MS to confirm (motion trains sit at ~132ms)
JITTER_MAX     = 0.15                   # std/mean of the good gaps — Flock is a metronome, junk that lands in-band is ragged
MAX_STRAYS     = 0.25                   # off-beat flashes allowed per pulse in a track — Flock is dark between pulses, flickering texture isn't


# STEP 5 — ALERT
ALERT_PULSES   = 10                     # on-beat pulses in a sighting before it ALERTS (~1s of strobe). Flock bursts run 4-5s / 45-55 pulses;
                                        # noise that lucks into 100ms gaps dies within a few — a 7-pulse one false-alerted on a still camera.
                                        # Shorter sightings are still saved, as "blip"
SIGHTING_GAP   = 3.0                    # s without Flock pulses = sighting over. Up close every pulse lights the whole scene, so many
                                        # spots blink at 10Hz at once — they all fold into one sighting instead of a dozen events


# RUN LOGS
IR_DIR         = Path(__file__).parent.parent / "database" / "ir"   # one folder per run: database/ir/<name>_<timestamp>/
FPS_CHECK_F    = 150                    # frame the real fps + settings get logged at (~5s in)


# RECORDER (-r)
RECORD_DIR     = IR_DIR / "recordings"  # one .avi per camera: database/ir/recordings/front_2026-12-19_21-30-00.avi
RECORD_CODEC   = "XVID"                 # ~1.5ms a frame + ~22MB/min per camera. MJPG is ~3x slower and ~9x bigger
RECORD_QUEUE   = 60                     # frames waiting to be saved, per camera (~2s). Full = skip saving that frame, the detector never waits
