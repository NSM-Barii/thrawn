# THIS WILL HOUSE SIDE UTILITIES FOR NON RADIO CODE


# UI IMPORTS
import pyfiglet


# ETC IMPORTS 
import threading, os, time, subprocess, json, shutil, tempfile, wave
from datetime import datetime
from pathlib import Path



# NSM IMPORTS
from vars import Variables


# CONSTANTS
console = Variables.console
LOCK    = Variables.LOCK
NAME = "thrawn"



# AS YOU GUYS KNOW OR SHOULD KNOWN I BRANCHED THIS PROGRAM OFF OF FLOCK-BACK AND HAVE YET TO DELETE SOME METHODS, SO NOT EVERY METHOD BELOW IS IN USE CURRENTLY!


class DataBase():
    """This will be a database for service uuids"""


    database_ir = Path(__file__).parent.parent / "database" / "ir_logs"


    @classmethod
    def push_ir(cls, save_data, path, verbose=False):
        """This method saves IR data (flashes, events, marks, per-frame stats) to a run folder file — database/ir/<run>/<file>"""

        try:

            folder = cls.database_ir / path

            path.parent.mkdir(parents=True, exist_ok=True)
            with open(str(path), "a") as file: file.write(json.dumps(save_data) + "\n")

            if verbose: console.print(f"[+] IR event pushed to: {path}", style="bold green")

        except Exception as e: console.print(f"[bold red]Exception Error:[bold yellow] {e}")

    

    @classmethod
    def init(cls):
        """This method will init the Thrawn session"""


        timestamp   = datetime.now().strftime("%Y_%m_%d__%H_%M_%S")



class Utilities():
    """Utilities"""


    @classmethod
    def clear_screen(cls):
        """This will be responsible for clear screening"""


        if os.name == "posix": os.system("clear")
        else: os.system("cls")


    @classmethod
    def welcome_ui(cls, iface , text="    WiFi \nHacking", font="dos_rebel", c1="bold red", c2="bold purple", skip=False):
        """This method will house the welcome message"""



        mode = 1


        if mode == 1:


            welcome = pyfiglet.figlet_format(text=text, font=font)
            
            print('\n\n')
            console.print(welcome, style=c2)
            console.print(f"\n[bold red]Current iface:[bold green] {iface}\n\n")
            if skip == False:
                console.input("[bold red]Press ENTER to Sniff! ")
            print('\n')


        

        elif mode == 2:

            fonts = pyfiglet.FigletFont.getFonts()


            for f in fonts:

                welcome = pyfiglet.figlet_format(text=text, font=f)

                console.print(welcome, style=c2)

                console.print(f"[bold blue]Current Font:[bold green] {f}\n\n")
                

                if f == "dos_rebel":
                    t = 3
                
                else:

                    t = 0.3



                time.sleep(t)
 
    
    @staticmethod
    def welcome_message(font="dos_rebel"):
        """This will be the welcome message that is displayed within the main menu"""
        
   
        print("\n\n")


        art = pyfiglet.figlet_format(text="  Thrawn", font=font)



        console.print(art, style="bold blue")
        
        

        console.print("        ========================================================================", style="bold blue")
        console.print(
        
           "            ===================  Developed by NSM Barii  ===================",
           style="bold red"

        )
        console.print("        ========================================================================", style="bold blue")
    

    @staticmethod
    def get_timestamp():
        """Simple universal method for returning timestamp"""

        time_stamp = datetime.now().strftime("%m/%d/%Y  -  %H:%M:%S"); return time_stamp




    @classmethod
    def _get_gps_cords(cls, timeout=10, verbose=False):
        """This will be used to get live gps cords"""


        from gps3 import gps3       # NOT USED YET — pip install gps3 when GPS gets added


        gps_socket = gps3.GPSDSocket()
        data_stream = gps3.DataStream()
        gps_socket.connect()
        gps_socket.watch()


        for new_data in gps_socket:

            try:

                if new_data:
                    data_stream.unpack(new_data)
                    print('Altitude = ', data_stream.TPV['alt'])
                    print('Latitude = ', data_stream.TPV['lat'])
                        
            except StopIteration: break

            except Exception as e:
                if verbose:
                    console.print(f"[bold red]GPS Exception Error: {e}")
                time.sleep(0.5)
                continue
                    


        return None, None



class TTS():
    """Spoken alerts — same idea as tarkin. Piper voice -> aplay, or espeak if Piper isn't installed"""


    mode     = None      # "piper" / "espeak" / None (silent)
    voice    = None
    speaking = False
    MODEL    = Path(__file__).parent.parent / "database" / "tts" / "en_US-lessac-medium.onnx"
    WAV      = os.path.join(tempfile.gettempdir(), f"thrawn_tts_{os.getpid()}.wav")




    @classmethod
    def speak(cls, say):
        """Non-blocking — runs in a background thread, drops lines that overlap one already speaking"""


        def t_speak():

            with Variables.LOCK:

                if cls.speaking: return False
                cls.speaking = True

            try:

                if cls.mode == "piper":
                    
                    with wave.open(cls.WAV, "w") as wav: cls.voice.synthesize_wav(say, wav)
                    subprocess.run(["aplay", cls.WAV], stderr=subprocess.DEVNULL)

                elif cls.mode == "espeak": 
                    
                    subprocess.run(["espeak", say], stderr=subprocess.DEVNULL)

                console.print(f"[green][TTS] Spoke:[yellow] {say}")

            except Exception as e: console.print(f"[bold red][!] TTS Error:[bold yellow] {e}")
            
            finally: cls.speaking = False


        if cls.mode: threading.Thread(target=t_speak, daemon=True).start()


    @classmethod
    def init(cls):
        """Pick whatever speech engine this machine actually has"""


        try:

            from piper.voice import PiperVoice
            cls.voice = PiperVoice.load(str(cls.MODEL))
            cls.mode  = "piper"


        except Exception as e:

            cls.mode = "espeak" if shutil.which("espeak") else None
            console.print(f"[bold red][!] Piper unavailable ({e}) — falling back to:[bold yellow] {cls.mode}")

        console.print(f"[bold green][INIT] Voice Module Initalized:[bold yellow] {cls.mode}")



