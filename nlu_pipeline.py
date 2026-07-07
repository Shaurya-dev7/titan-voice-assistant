import re
from enum import Enum
from dataclasses import dataclass
from rapidfuzz import fuzz

class Intent(Enum):
    ADMIN_COMMAND = "ADMIN_COMMAND"
    ASSISTANT_IDENTITY = "ASSISTANT_IDENTITY"
    CALCULATE = "CALCULATE"
    CLIPBOARD_CLEAR = "CLIPBOARD_CLEAR"
    CLIPBOARD_COPY = "CLIPBOARD_COPY"
    CLIPBOARD_PASTE = "CLIPBOARD_PASTE"
    CLIPBOARD_READ = "CLIPBOARD_READ"
    CLOSE_APPLICATION = "CLOSE_APPLICATION"
    CONTROL_BRIGHTNESS_DOWN = "CONTROL_BRIGHTNESS_DOWN"
    CONTROL_BRIGHTNESS_SET = "CONTROL_BRIGHTNESS_SET"
    CONTROL_BRIGHTNESS_UP = "CONTROL_BRIGHTNESS_UP"
    CONTROL_VOLUME_DOWN = "CONTROL_VOLUME_DOWN"
    CONTROL_VOLUME_MUTE = "CONTROL_VOLUME_MUTE"
    CONTROL_VOLUME_SET = "CONTROL_VOLUME_SET"
    CONTROL_VOLUME_UP = "CONTROL_VOLUME_UP"
    CONVERSATIONAL = "CONVERSATIONAL"
    EMPTY_RECYCLE_BIN = "EMPTY_RECYCLE_BIN"
    EXIT_ASSISTANT = "EXIT_ASSISTANT"
    GET_BATTERY = "GET_BATTERY"
    GET_CPU_USAGE = "GET_CPU_USAGE"
    GET_DATE = "GET_DATE"
    GET_DISK_SPACE = "GET_DISK_SPACE"
    GET_IP_ADDRESS = "GET_IP_ADDRESS"
    GET_RAM_USAGE = "GET_RAM_USAGE"
    GET_SYSTEM_INFO = "GET_SYSTEM_INFO"
    GET_TIME = "GET_TIME"
    HELP_REQUEST = "HELP_REQUEST"
    HOTKEY_CLOSE_TAB = "HOTKEY_CLOSE_TAB"
    HOTKEY_NEW_TAB = "HOTKEY_NEW_TAB"
    HOTKEY_PRINT = "HOTKEY_PRINT"
    HOTKEY_REFRESH = "HOTKEY_REFRESH"
    HOTKEY_ZOOM_IN = "HOTKEY_ZOOM_IN"
    HOTKEY_ZOOM_OUT = "HOTKEY_ZOOM_OUT"
    MEDIA_NEXT = "MEDIA_NEXT"
    MEDIA_PAUSE = "MEDIA_PAUSE"
    MEDIA_PLAY = "MEDIA_PLAY"
    MEDIA_PREVIOUS = "MEDIA_PREVIOUS"
    OPEN_APPLICATION = "OPEN_APPLICATION"
    OPEN_RECENT_FILES = "OPEN_RECENT_FILES"
    OPEN_WEBSITE = "OPEN_WEBSITE"
    POWER_CANCEL_SHUTDOWN = "POWER_CANCEL_SHUTDOWN"
    POWER_HIBERNATE = "POWER_HIBERNATE"
    POWER_RESTART = "POWER_RESTART"
    POWER_SHUTDOWN = "POWER_SHUTDOWN"
    POWER_SLEEP = "POWER_SLEEP"
    SCREEN_CONTROL = "SCREEN_CONTROL"
    SEARCH_GOOGLE = "SEARCH_GOOGLE"
    SEARCH_START_MENU = "SEARCH_START_MENU"
    SEARCH_YOUTUBE = "SEARCH_YOUTUBE"
    SET_TIMER = "SET_TIMER"
    TEXT_REDO = "TEXT_REDO"
    TEXT_SAVE = "TEXT_SAVE"
    TEXT_SELECT_ALL = "TEXT_SELECT_ALL"
    TEXT_UNDO = "TEXT_UNDO"
    TOGGLE_BLUETOOTH = "TOGGLE_BLUETOOTH"
    TOGGLE_WIFI = "TOGGLE_WIFI"
    TYPE_TEXT = "TYPE_TEXT"
    WINDOW_CLOSE = "WINDOW_CLOSE"
    WINDOW_FULLSCREEN = "WINDOW_FULLSCREEN"
    WINDOW_MAXIMIZE = "WINDOW_MAXIMIZE"
    WINDOW_MINIMIZE_ALL = "WINDOW_MINIMIZE_ALL"
    WINDOW_SNAP_LEFT = "WINDOW_SNAP_LEFT"
    WINDOW_SNAP_RIGHT = "WINDOW_SNAP_RIGHT"
    WINDOW_SWITCH = "WINDOW_SWITCH"
    UNKNOWN = "UNKNOWN"

@dataclass
class NLUResult:
    intent: Intent
    target: str = ""

def extract_number(command: str):
    match = re.search(r'\b(\d+)\b', command)
    if match:
        return int(match.group(1))
    
    word_nums = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, 
                 "ten": 10, "twenty": 20, "thirty": 30, "fifty": 50, 
                 "hundred": 100, "full": 100, "half": 50, "max": 100, "min": 0}
    for w, n in word_nums.items():
        if w in command.lower(): return n
    return None

def fuzzy_match(word: str, target: str, threshold: float) -> bool:
    # rapidfuzz fuzz.ratio returns 0-100. The threshold from app.py seems to be 0.6 meaning 60%
    return fuzz.ratio(word.lower(), target.lower()) >= (threshold * 100)

def process_nlu(command: str, wake_words: list = None) -> NLUResult:
    """A simplistic regex/keyword mapper to reconstruct the missing nlu_pipeline for app.py."""
    if not command:
        return NLUResult(Intent.UNKNOWN)
        
    cmd = command.lower()
    
    if wake_words:
        for w in wake_words:
            if cmd.startswith(w):
                cmd = cmd[len(w):].strip()
                break

    # Identity / Help
    if "who are you" in cmd or "your name" in cmd:
        return NLUResult(Intent.ASSISTANT_IDENTITY)
    if "help" in cmd or "what can you do" in cmd:
        return NLUResult(Intent.HELP_REQUEST)
    if cmd in ["exit", "quit", "stop", "goodbye", "bye", "shut down assistant"]:
        return NLUResult(Intent.EXIT_ASSISTANT)

    # Opening Apps and Websites
    if cmd.startswith("open"):
        target = cmd.replace("open", "").strip()
        # Some simple heuristics to guess if it's a website or app
        if target in ["google", "youtube", "facebook", "twitter", "reddit", "netflix", "spotify", "github", "chatgpt", "gmail", "whatsapp", "amazon"]:
            return NLUResult(Intent.OPEN_WEBSITE, target)
        if "." in target:
            return NLUResult(Intent.OPEN_WEBSITE, target)
        return NLUResult(Intent.OPEN_APPLICATION, target)

    if cmd.startswith("close"):
        target = cmd.replace("close", "").strip()
        if not target:
            return NLUResult(Intent.WINDOW_CLOSE)
        return NLUResult(Intent.CLOSE_APPLICATION, target)

    # System Queries
    if "battery" in cmd: return NLUResult(Intent.GET_BATTERY)
    if "cpu" in cmd: return NLUResult(Intent.GET_CPU_USAGE)
    if "ram" in cmd or "memory" in cmd: return NLUResult(Intent.GET_RAM_USAGE)
    if "disk" in cmd or "space" in cmd: return NLUResult(Intent.GET_DISK_SPACE)
    if "ip address" in cmd or "my ip" in cmd: return NLUResult(Intent.GET_IP_ADDRESS)
    if "time" in cmd: return NLUResult(Intent.GET_TIME)
    if "date" in cmd: return NLUResult(Intent.GET_DATE)
    if "system info" in cmd: return NLUResult(Intent.GET_SYSTEM_INFO)

    # Volume Controls
    if "volume" in cmd or "sound" in cmd:
        if "up" in cmd or "increase" in cmd: return NLUResult(Intent.CONTROL_VOLUME_UP)
        if "down" in cmd or "decrease" in cmd: return NLUResult(Intent.CONTROL_VOLUME_DOWN)
        if "mute" in cmd or "silence" in cmd: return NLUResult(Intent.CONTROL_VOLUME_MUTE)
        if "set" in cmd: return NLUResult(Intent.CONTROL_VOLUME_SET)
    
    # Brightness Controls
    if "brightness" in cmd:
        if "up" in cmd or "increase" in cmd: return NLUResult(Intent.CONTROL_BRIGHTNESS_UP)
        if "down" in cmd or "decrease" in cmd: return NLUResult(Intent.CONTROL_BRIGHTNESS_DOWN)
        if "set" in cmd: return NLUResult(Intent.CONTROL_BRIGHTNESS_SET)

    # Media Controls
    if "play" in cmd: return NLUResult(Intent.MEDIA_PLAY)
    if "pause" in cmd: return NLUResult(Intent.MEDIA_PAUSE)
    if "next" in cmd: return NLUResult(Intent.MEDIA_NEXT)
    if "previous" in cmd: return NLUResult(Intent.MEDIA_PREVIOUS)

    # Search
    if "search youtube for" in cmd:
        return NLUResult(Intent.SEARCH_YOUTUBE, cmd.split("for")[-1].strip())
    if "search google for" in cmd or "search for" in cmd:
        return NLUResult(Intent.SEARCH_GOOGLE, cmd.split("for")[-1].strip())

    # Window Management
    if "minimize all" in cmd: return NLUResult(Intent.WINDOW_MINIMIZE_ALL)
    if "maximize" in cmd: return NLUResult(Intent.WINDOW_MAXIMIZE)
    if "fullscreen" in cmd: return NLUResult(Intent.WINDOW_FULLSCREEN)
    if "snap left" in cmd: return NLUResult(Intent.WINDOW_SNAP_LEFT)
    if "snap right" in cmd: return NLUResult(Intent.WINDOW_SNAP_RIGHT)
    if "switch window" in cmd: return NLUResult(Intent.WINDOW_SWITCH)

    # Default fallback
    return NLUResult(Intent.UNKNOWN)
