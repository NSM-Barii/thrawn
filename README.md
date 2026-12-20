<div align="center">
  <img src="assets/banner.svg" alt="THRAWN" width="100%"/>
</div>

# Thrawn

> **Work in progress.** Detection works, but expect things to change.

Thrawn finds **Flock Safety license plate cameras by their infrared flash**.

At night, a Flock camera lights up plates with **850nm infrared**. You can't see it, but a near-infrared (NIR) camera can. It blinks **10 times a second** (20ms on, 80ms off) in bursts of a few seconds. Thrawn watches up to 3 cameras at once and alerts you, on screen and by voice, when it sees that rhythm.

It only watches. Nothing is transmitted.

<div align="center">
  <img src="pics/rig.jpg" alt="The Thrawn 3-camera rig held in one hand, with one camera's IR LEDs glowing" width="42%"/>
  <img src="pics/me_and_thrawn.jpg" alt="NSM Barii holding up the Thrawn rig, labeled IR Detection System" width="53%"/>
  <p><em>The 3-camera rig, fully 3D printed</em></p>
  <img src="pics/detections.jpg" alt="Four Thrawn camera views from one drive, each with a red FLOCK IR alert" width="90%"/>
  <p><em>Four alerts from one drive. Red = the rhythm matched, yellow = still being checked</em></p>
</div>

---

## Video

Full video explaining how it all works: **YouTube link :?** (not uploaded yet)

<!-- TODO: put the YouTube link here -->

---

## How it works

1. **New spots:** find what just got brighter than the background
2. **Goes dark:** a real pulse is only 20ms, so it has to disappear right away
3. **Track:** follow the same blinking spot from frame to frame, even while driving
4. **Rhythm:** the gaps between blinks have to be steady and about 100ms
5. **Alert:** 10 blinks on beat = Flock

No AI, just brightness and timing. Every number it uses is in `src/settings.py`.

<div align="center">
  <img src="pics/ir_flashlight.jpg" alt="An infrared flashlight glowing purple on camera, with the Thrawn rig and its IR LEDs behind it" width="80%"/>
  <p><em>An infrared flashlight next to the rig. Your eyes can barely see this light, but a camera can</em></p>
</div>

---

## Hardware

**Linux only:** you need a Linux PC.

| Part | Used for |
|---|---|
| [Arducam OV2710 day/night USB camera](https://www.amazon.com/dp/B0829HZ3Q7) **x3** | the cameras (1 or 2 also works) |
| [USB 2.0 splitter, 1 to 3](https://www.amazon.com/dp/B0GH45DKS7) | all 3 cameras on one USB port |
| [USB panel mount coupler](https://www.amazon.com/dp/B0FHCTSZSM) | the USB port on the bottom of the box |
| [USB extension cable, 10ft](https://www.amazon.com/dp/B08FJ8Z4TJ) | from the roof to the computer |
| [ASA filament, black](https://www.amazon.com/dp/B0FB9CX7GZ) | the 3D prints |
| [M3 heat-set inserts](https://www.amazon.com/dp/B0FKBJ8LH6) | holding the prints together |
| [M2 heat-set inserts](https://www.amazon.com/dp/B0D3VD2TBN) | mounting the cameras |
| [M2 screw kit](https://www.amazon.com/dp/B0GKMVNG4D) | mounting the cameras |
| [M3 screw kit](https://www.amazon.com/dp/B0FQJQNHF5) | holding the prints together |

How many of each to buy is in [`materials/`](materials/). The 3D files, print settings and assembly steps are in [`stl/`](stl/).

**Setup tips**
- Cover the camera's light sensor with tape so it stays in night mode, and cover its 6 built-in IR LEDs.
- Mount the cameras solid. Shaking looks like flashing.
- Flock cameras read rear plates, so a camera facing **backward** gets the best view.

Using a different NIR camera? Add its USB ID (from `lsusb`) to `CAMERA_USB_IDS` in `src/settings.py` and submit a pull request so others can enjoy.

---

## Install

```bash
sudo apt install v4l-utils python3-venv -y
git clone https://github.com/nsm-barii/thrawn.git
cd thrawn/src
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Voice alerts (optional)**, with the venv still active:

```bash
bash ../database/tts/install_tts.sh
```

---

## Set up your cameras

Thrawn finds and uses every supported camera plugged in. You just tell it which one faces which way.

**1.** List your cameras and the USB port each one is on:

```bash
python3 main.py --list
```

**2.** Start Thrawn with your ports:

```bash
python3 main.py --port-left 5.2 --port-front 5.1 --port-right 5.3
```

Those 3 ports are also the defaults, so if yours match you can just run `python3 main.py`.

---

## Usage

```bash
python3 main.py                   # find and watch every camera
python3 main.py --list            # list your cameras and their ports
python3 main.py -r                # also record raw video to database/ir/recordings/
python3 main.py -nt               # no voice alerts
python3 main.py -ir video.avi     # replay a recording
python3 main.py -h                # all options
```

Press **q** in the window to quit.

---

## Limits

- **Works best in the dark.** It can still catch some around sunrise, but daylight makes the flash harder to see.
- **False alerts happen.** Headlights, reflections and shaking can sometimes look like the rhythm.
- **Not 100% unique to Flock.** Some traffic signal priority systems (Opticom) also blink IR at about 10Hz.
- An alert means the rhythm matched. Look before you call it a Flock.

---

## Status

- [x] 10Hz rhythm detection
- [x] 3 cameras at once, with auto-reconnect
- [x] Left / front / right camera names
- [x] Raw video recording
- [ ] Detection logs
- [ ] GPS

---

## Contributing

I'm open to contributions and pull requests! Some ways to help:

- Add the USB ID of another NIR camera that works
- Cut down on false alerts
- Improve the 3D prints or fit them to other cars

Found a bug or have an idea? Open an issue.

---

## Related

- **[flock-back](https://github.com/nsm-barii/flock-back):** finds Flock cameras over WiFi / BLE
- **[flock-down](https://github.com/nsm-barii/flock-down):** Android app that maps Flock cameras
- **[Dooku](https://github.com/nsm-barii/dooku):** the wardriving rig

Built on the research in [Noflock / Flock-IR-Detection](https://github.com/Noflock/Flock-IR-Detection).

---

## Disclaimer

Thrawn is for **education and research**. It only watches for light that cameras already give off. It doesn't jam, block, hack or damage anything, and please don't use it to do that.

- Alerts can be wrong, and no alert doesn't mean there's no camera.
- Keep your eyes on the road. Set it up before you drive, or let a passenger run it.
- The roof mount was made for **my car, a Cadillac**. The camera box works with other cars and sunroofs, you just have to make your own roof connectors. See [`stl/`](stl/).
- You're responsible for mounting it safely and following your local laws.
- Not affiliated with Flock Safety. Use it at your own risk.

---

[MIT License](LICENSE). Developed by NSM Barii.
