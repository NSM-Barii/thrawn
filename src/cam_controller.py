# THIS MODULE WILL BE RESPONSIBLE FOR FINDINGS AND ASSIGNING CAMERA ROLES
# NO DETECTION LOGIC SHALL TOUCH THIS MODULE


# ETC IMPORTS
from pathlib import Path
import cv2, time, shutil, subprocess

# NSM IMPORTS
from vars import Variables
from settings import CAMERA_USB_IDS, FPS, EXPOSURE_US

# CONSTANTS
console = Variables.console
c1      = "bold red"
c2      = "yellow"
space   = "    "





class Cameras():
    """This class will be responsible for finding, opening and reading the NIR cameras"""



    @classmethod
    def is_ir_camera(cls, model):
        """This method will return True if a camera's USB ID (from its sysfs modalias, "usb:v0C45p6366...") is in CAMERA_USB_IDS"""


        for vendor, product in CAMERA_USB_IDS:

            usb_id = f"v{vendor:04X}p{product:04X}"  # (0x0C45, 0x6366) -> "v0C45p6366"

            if usb_id in model: return True          # "v0C45p6366" is inside "usb:v0C45p6366d0100dc..."


        return False



    @classmethod
    def find_all(cls, ir_only=False, verbose=False):
        """This method will return every camera plugged in (or only the NIR ones) as [(source, name, model, port)]"""


        cams = []; numbers = []
        path = "/sys/class/video4linux"


        # SORT BY NUMBER — so video10 comes after video9, not before video2
        for node in Path(path).glob("video*"):

            number = int(node.name.replace("video", ""))
            numbers.append((number, node))

        numbers.sort()


        if verbose: console.print(f"[bold yellow]\n[!] Querying Cameras...\n")

        for number, node in numbers:

            try:

                # each UVC camera makes 2 nodes (video + metadata) — index 0 is the video one
                if (node / "index").read_text().strip() != "0": continue

                source = f"/dev/{node.name}"                                  # "/dev/video6"
                name   = (node / "name").read_text().strip()                  # "USB Camera: USB Camera"
                model  = (node / "device" / "modalias").read_text().strip()   # "usb:v0C45p6366d0100..."
                usb    = (node / "device").resolve().name                     # "1-5.2:1.0"

                port   = usb.split("-")[1].split(":")[0] if "-" in usb else "?"    # "1-5.2:1.0" -> "5.2:1.0" -> "5.2"


                if verbose: console.print(f"{space}source: {source} - name: {name} - model: {model} - usb: {usb} - port: {port}")


                cams.append((source, name, model, port))

            except OSError: continue                                          # camera unplugged mid-scan


        if ir_only: return [c for c in cams if cls.is_ir_camera(c[2])]

        return cams



    @classmethod
    def roles(cls):
        """This method will return the camera names the user set, mapped to their USB port (--port-left / --port-front / --port-right)"""


        # THIS ORDER IS THE ORDER THE CAMERAS SHOW UP IN — left, front, right (like looking out the windshield)
        roles = {
            "left":  Variables.port_left,
            "front": Variables.port_front,
            "right": Variables.port_right,
        }

        return roles



    @classmethod
    def role_of(cls, port):
        """This method will return the name the user gave the camera on this port — or the port itself if it has none"""


        for role, role_port in cls.roles().items():

            if role_port == port: return role            # "5.1" -> "front"


        return port                                      # not one of the user's ports -> keep showing "5.4"



    @classmethod
    def sort_by_role(cls, picked):
        """This method will put the cameras in role order — left, front, right — then any camera without a name"""


        ordered = []


        for role, port in cls.roles().items():

            for cam in picked:
                if cam[2] == port: ordered.append(cam)          # cam = (source, name, port)


     
        for cam in picked:
            if cam not in ordered: ordered.append(cam)


        return ordered



    @classmethod
    def warn_unnamed(cls, picked):
        """This method will warn about cameras whose port doesn't match any role — they show up as a port number, not a name"""


        role_ports = list(cls.roles().values())

        for source, name, port in picked:

            if port in role_ports: continue

            console.print(f"[{c1}][!] Camera on port {port} has no name[{c2}] — your roles expect ports {', '.join(role_ports)}. "
                          f"Set it with --port-front / --port-left / --port-right {port}")



    @classmethod
    def check_roles(cls):
        """This method will be responsible for finding ports and mapping them to the port name given by user"""


        cams    = cls.find_all(verbose=True)
        plugged = [port for source, name, model, port in cams]


        # ROLES
        roles = cls.roles()

        console.print(f"\n[bold green][+] Camera Roles:")

        for role, port in roles.items():

            if port in plugged: console.print(f"    [{c1}]{role:<6}[{c2}] port {port}")
            else:               console.print(f"    [{c1}]{role:<6}[bold red] port {port} — NOTHING PLUGGED IN")


        return cams


    @classmethod
    def pick(cls, source):
        """This method will turn -ir into a camera object that can be used to open a video feed"""


 

        if source in ["arducam", "all"]:

            picked = []

            for src, name, model, port in cls.find_all(ir_only=True):
                picked.append((src, name, port))

            picked = cls.sort_by_role(picked)
            cls.warn_unnamed(picked)

            return picked


        # ONE CAMERA — "-ir 2" / "-ir /dev/video2" / "-ir recording.avi"
        source = str(source)
        dev    = f"/dev/video{source}" if source.isdigit() else source        # "2" -> "/dev/video2"

        for src, name, model, port in cls.find_all():
            if src == dev: return [(source, name, port)]


        # NOT A PLUGGED IN CAMERA
        return [(source, Path(source).name, "?")]



    @classmethod
    def locate(cls, cam):
        """This method will find where a camera is right now, by port"""


        if cam.port == "?": return cam.source


        for src, name, model, port in cls.find_all():

            if port == cam.port: return src

        raise RuntimeError(f"Nothing plugged into port: {cam.port}")



    @classmethod
    def grabber(cls, source, is_file):
        """This method will open a camera (or recorded video) and return (grab, close) — grab() gives (ts, gray frame)"""



        cap = cls.open_camera(source, is_file)



        def grab():

            ok, frame = cap.read()
            if not ok: raise RuntimeError("camera read failed")

            # live: host clock. Video: its own clock — it reads way faster than 30fps
            ts = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000 if is_file else time.monotonic()

            # some cameras ignore the 640x480 request — the detector's background and the HUD need one fixed size
            if frame.shape[:2] != (480, 640): frame = cv2.resize(frame, (640, 480))

            return ts, cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


        return grab, cap.release



    @classmethod
    def open_camera(cls, source, is_file=False):
        """This method will be responsible for opening and configuring a camera - MJPG 640x480 @ FPS"""


        # I DESPISE COMMENTS BUT THIS TYPE OF CODING IS NEW TO ME SO I WILL HAVE REFERENCES INGRAINED FOR NOW
        backend = cv2.CAP_ANY if is_file else cv2.CAP_V4L2              # WHICH DRIVER WE WILL USE TO TALK TO THE CAMERA // V4L2 == Linux own camera / ANY == Figure it out. LOL for files
        source  = int(source) if str(source).isdigit() else source      
        cap     = cv2.VideoCapture(source, backend)                    # THIS IS THE HANDLE TO THE CAMERA (object)

        if not cap.isOpened(): raise RuntimeError(f"can't open camera: {source}")


        # CONSTANTS FOR CAMERA CONFIG // NEVER CHANGE THIS UNLESS SERIOUS TESTING HAS BEEN DONE
        # MJPG @ 640x480 — YUY2 over USB2 can't hold 30fps at higher res (Arducam OV2710 does MJPG 30fps at all sizes)
        cap.set(cv2.CAP_PROP_FOURCC,        cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,   640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT,  480)
        cap.set(cv2.CAP_PROP_FPS,           FPS)
        cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1)                  # 1 == manual on V4L2
        cap.set(cv2.CAP_PROP_EXPOSURE,      EXPOSURE_US / 100)  # V4L2 exposure units are 100us
        cap.set(cv2.CAP_PROP_BUFFERSIZE,    2)                  # 1 drops frames (68ms gaps = a whole Flock pulse lost), 2 holds ~29.4fps



        # STOP THE CAMERA FROM DROPPING FPS IN THE DARK
        # In the dark a webcam quietly slows down to soak up more light per frame — that would wreck the 30fps timing at night.
        # v4l2-ctl is a Linux tool that changes camera settings. The setting has 2 names depending on the kernel, so we try both
        has_v4l2_ctl = shutil.which("v4l2-ctl") is not None      # is the tool installed?

        if has_v4l2_ctl and not is_file:                         # a video file has no camera settings to change

            dev = f"/dev/video{source}" if str(source).isdigit() else source      # 2 -> "/dev/video2"

            settings = [
                "exposure_dynamic_framerate=0",                  # newer kernels call it this
                "exposure_auto_priority=0",                      # older kernels call it this
            ]

            for setting in settings:

                command = ["v4l2-ctl", "-d", dev, "-c", setting]       # same as typing: v4l2-ctl -d /dev/video2 -c exposure_dynamic_framerate=0

                subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # DEVNULL = hide its output, the wrong name just fails quietly



        # NOW TO RETURN THE OBJECT
        return cap


# THE BELOW IS FOR MODULAR TESTING ONLY
if __name__ == "__main__": 
    
    Cameras.check_roles()
