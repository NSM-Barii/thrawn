# THIS WILL BE USED TO HOUSE MODULE WIDE VARIABLES



# IMPORTS
import threading
from rich.console import Console




class Variables():
    """This will house program wide variables"""


    ir          = False
    tts         = True
    record      = False

    # PORTS
    port_num   = 3
    port_front = "5.1"      # ONLY USE STRINGS // FUCK NUMBERS LOLOL
    port_left  = "5.2"
    port_right = "5.3"

    LOCK = threading.RLock()
    console = Console()

    gps     = False
    help    = False
    verbose = False

    BACKGROUND = True

