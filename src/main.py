# THIS MODULE WILL HOUSE THE MAIN CODE PERTAINING TO PROGRAM WIDE VARS AND HOW THERE ASSIGNED (value)


# IMPORTS
import argparse
from pathlib import Path

# NSM MODULES
from vars import Variables
from database import Utilities
from ir_watcher import IR_Watcher
from cam_controller import Cameras
from settings import IR_DIR

# CONSTANTS
console  = Variables.console
c1 = "bold green"
c2 = "bold yellow"
c3 = "bold red"
c4 = "bold blue"


class Main_UI():
    """This module will be responsible for housing UI code"""



    @classmethod
    def main_menu(cls):
        """This will be the main menu before booting in"""



        parser = argparse.ArgumentParser(
        description="Thrawn — NIR Flock camera detection",
        add_help=False 
        )


        parser.add_argument("-h", "--help", action="store_true", help="show this menu")
        parser.add_argument("--list", action="store_true", help="This will list all available cameras")
        parser.add_argument("-ir", default="arducam", help="arducam (default: every NIR camera plugged in, found by USB ID), or one camera: index (0) / path (/dev/video0)")
        parser.add_argument("--x",  required=False, help="run folder name, e.g. car-test-3 -> database/ir/car-test-3_<timestamp>/")
        parser.add_argument("-nt", action="store_true", help="no TTS — don't speak alerts")
        parser.add_argument("-r",  action="store_true", help="record raw video from every camera -> database/ir/recordings/")
        
        parser.add_argument("--port-front", default=Variables.port_front,  help="Use this option to assign port")
        parser.add_argument("--port-left",  default=Variables.port_left,  help="Use this option to assign port")
        parser.add_argument("--port-right", default=Variables.port_right,  help="Use this option to assign port")

        args = parser.parse_args()

        if args.help: parser.print_help(); exit()

        Variables.ir        = args.ir
        Variables.tts       = not args.nt
        Variables.record    = args.r
        IR_Watcher.run_name = args.x or False

        
        Variables.port_front = args.port_front
        Variables.port_left  = args.port_left
        Variables.port_right = args.port_right
      

        if args.list: 
            from cam_controller import Cameras
            Cameras.check_roles()
            return False

        
        Utilities.clear_screen()
        Utilities.welcome_message(); print('\n\n')


        stats = (
            f"[{c1}] [+] IR Camera:[{c4}] {Variables.ir}\n"
            f"[{c1}] [+] Recording:[{c4}] {Variables.record}\n"
            f"[{c1}] [+] IR Save:[{c4}] {IR_DIR}"
        )

        console.print(
            f"\n[{c1}]=========   CONSTANTS   =========\n",
            stats,
            f"\n[{c1}]=================================\n"
        )


        if IR_Watcher.main(): IR_Watcher.ui()     # ONE THREAD PER WINDOW + TILED WINDOW


if __name__ == "__main__": Main_UI.main_menu()




        