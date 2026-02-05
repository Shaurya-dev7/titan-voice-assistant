"""
Voice Assistant with NLU Pipeline
==================================

Enhanced voice assistant using a layered, rule-based Natural Language Understanding pipeline.
Supports natural, human-like phrasing for PC control commands.

Features:
- Wake word detection ("Hey Titan")
- Conversation mode with timeout
- Intent-based command execution
- Admin command protection
- Professional, polite responses
"""

import speech_recognition as sr
import pyttsx3
import sys
import webbrowser
import os
import datetime
import subprocess
import random
import time

# Import NLU Pipeline
from nlu_pipeline import process_nlu, Intent, NLUResult

# --- CONFIGURATION ---
ADMIN_KEYWORDS = ["shutdown", "restart", "log out", "logout", "sleep system", "sleep"]

# Wake word and common misrecognition variations (very extensive list)
WAKE_WORD = "hey titan"
WAKE_WORD_VARIATIONS = [
    # "Hey Titan" variations
    "hey titan", "hey tighten", "hey tyton", "hey tytan", "hey titam",
    "hey tight", "hey tie tan", "hey typing", "hey type in", "hey taipan",
    "a titan", "8 titan", "hey titan please", "hey titen", "hey taitin",
    # Single word "Titan" variations (most common!)
    "titan", "tytan", "tighten", "tyton", "titam", "typing", "taipan",
    "tight", "titen", "titan's", "titans", "title", "tie tan", "taitin",
    # Common speech recognition mistakes
    "fight in", "fighting", "heighten", "lighten", "frighten", "whiten",
    "tighton", "python", "triton", "brighton", "titan's", "tightest",
    # Hindi/accent influenced
    "titan", "taitan", "taitin", "tie tun", "thai ten", "type on",
    # Partial matches (user might say "hey" before full word)
    "hey", "hay titan", "hi titan", "high titan", "i titan",
]

# Temporary passphrase for admin authentication (will be replaced by biometrics later)
ADMIN_PASSPHRASE = "titan authorize"
# Accept these variations for passphrase (speech recognition often varies)
ADMIN_PASSPHRASE_VARIATIONS = [
    "titan authorize", "titan authorise", "titan authorized", "titan authorised",
    "titan authority", "titan authentic", "titan author", "titan offers",
    "tight and authorize", "tighten authorize", "type and authorize",
    "titan access", "titan admin"
]

# Conversation mode timeout (in seconds) - Titan stays awake for this duration
CONVERSATION_TIMEOUT = 300  # 5 minutes

# Microphone device index - change if Titan can't hear you
# Run: python -c "import speech_recognition as sr; print(sr.Microphone.list_microphone_names())"
# Your mics: 0=Sound Mapper, 1=Realtek Mic Array, etc.
MIC_DEVICE_INDEX = 1  # Set to 1 for Realtek Microphone Array

# Initialize TTS engine (will be reinitialized each call)
engine = None


# =============================================================================
# CORE FUNCTIONS
# =============================================================================

def speak(text):
    """Speaks the given text with a natural female voice."""
    global engine
    print(f"[Titan]: {text}")
    
    try:
        # Reinitialize engine each time to prevent it from getting stuck
        engine = pyttsx3.init()
        
        # Configure voice settings for natural female voice
        voices = engine.getProperty('voices')
        
        # Try to find the best female voice (prefer Zira, Hazel, or any female)
        female_voice = None
        for voice in voices:
            voice_name = voice.name.lower()
            # Windows usually has: David (male), Zira (female), Hazel (female UK)
            if 'zira' in voice_name or 'hazel' in voice_name:
                female_voice = voice.id
                break
            elif 'female' in voice_name or 'woman' in voice_name:
                female_voice = voice.id
                break
        
        # Fallback: pick second voice (usually female on Windows)
        if not female_voice and len(voices) > 1:
            female_voice = voices[1].id
        
        if female_voice:
            engine.setProperty('voice', female_voice)
        
        # Natural speech settings
        engine.setProperty('rate', 165)    # Slightly slower for naturalness (default ~200)
        engine.setProperty('volume', 0.95)  # Slightly below max for clarity
        
        engine.say(text)
        engine.runAndWait()
        engine.stop()
        del engine  # Explicit cleanup for Windows
        engine = None
    except Exception as e:
        print(f"[TTS ERROR]: {e}")
        print("[TTS] Speech failed - check audio output device")


def test_tts():
    """Tests if text-to-speech is working."""
    print("\n=== TTS TEST ===")
    print("You should hear 'Voice test successful'...")
    speak("Voice test successful.")
    print("[If you didn't hear anything, check your volume or audio output device.]\n")


def test_microphone():
    """Tests if the microphone is working."""
    print("\n=== MICROPHONE TEST ===")
    print(f"Using microphone device index: {MIC_DEVICE_INDEX}")
    print("Say something now (3 seconds)...")
    
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone(device_index=MIC_DEVICE_INDEX) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=3)
            try:
                text = recognizer.recognize_google(audio)
                print(f"[SUCCESS] Microphone working! Heard: '{text}'")
                return True
            except sr.UnknownValueError:
                print("[WARNING] Microphone captured audio but couldn't understand speech.")
                return True
    except sr.WaitTimeoutError:
        print("[FAIL] No audio detected! Check your microphone.")
        return False
    except Exception as e:
        print(f"[ERROR] Microphone test failed: {e}")
        return False


def listen(recognizer, source, context="wake"):
    """Listens for audio input with optimized settings."""
    phrase_limit = 3 if context == "wake" else 8  # Reduced from 10 to 8 seconds
    
    try:
        audio = recognizer.listen(source, timeout=None, phrase_time_limit=phrase_limit)
        text = recognizer.recognize_google(audio).lower()
        print(f"\n[Heard]: '{text}'")
        return text
    except sr.UnknownValueError:
        print(".", end="", flush=True)
        return None
    except sr.RequestError:
        print("\n[Error] Network issue with speech recognition.")
        return None
    except Exception as e:
        print(f"\n[Error] {e}")
        return None


# =============================================================================
# ADMIN AUTHENTICATION
# =============================================================================

def authenticate_admin(recognizer, source):
    """
    Temporary passphrase-based admin authentication.
    This will be replaced by face + lip + voice biometrics in future steps.
    
    Returns:
        bool: True if authentication successful, False otherwise
    """
    print("\n[DEBUG] Admin authentication flow started")
    
    speak("This is an admin command. Please say the admin passphrase.")
    
    # Listen for passphrase
    passphrase = listen(recognizer, source, context="command")
    
    if passphrase is None:
        print("[DEBUG] No passphrase received")
        speak("I didn't hear a passphrase. Authentication failed.")
        return False
    
    print(f"[DEBUG] Received passphrase attempt: '{passphrase}'")
    
    # Check passphrase against all variations (case-insensitive, with fuzzy matching)
    passphrase_lower = passphrase.lower()
    
    # Check exact match first
    if ADMIN_PASSPHRASE in passphrase_lower:
        print("[DEBUG] Passphrase matched - authentication successful")
        return True
    
    # Check variations
    for variation in ADMIN_PASSPHRASE_VARIATIONS:
        if variation in passphrase_lower:
            print(f"[DEBUG] Passphrase matched variation '{variation}' - authentication successful")
            return True
    
    # Fuzzy check - if both "titan" (or variation) and "auth" present
    titan_variants = ["titan", "tighten", "type an", "tight and", "typing"]
    auth_variants = ["auth", "offer", "access", "admin"]
    has_titan = any(tv in passphrase_lower for tv in titan_variants)
    has_auth = any(av in passphrase_lower for av in auth_variants)
    
    if has_titan and has_auth:
        print("[DEBUG] Fuzzy passphrase match - authentication successful")
        return True
    
    print("[DEBUG] Passphrase did not match")
    speak("Authentication failed. Access denied.")
    return False


# =============================================================================
# WEBSITE HANDLERS
# =============================================================================

# Website URL mapping - Comprehensive list
WEBSITE_URLS = {
    # Search engines
    "google": "https://google.com",
    "bing": "https://bing.com",
    "duckduckgo": "https://duckduckgo.com",
    "yahoo": "https://yahoo.com",
    
    # Social media
    "youtube": "https://youtube.com",
    "facebook": "https://facebook.com",
    "instagram": "https://instagram.com",
    "twitter": "https://twitter.com",
    "x": "https://twitter.com",  # Twitter/X
    "linkedin": "https://linkedin.com",
    "reddit": "https://reddit.com",
    "pinterest": "https://pinterest.com",
    "snapchat": "https://snapchat.com",
    "tiktok": "https://tiktok.com",
    "tumblr": "https://tumblr.com",
    "quora": "https://quora.com",
    
    # Communication
    "gmail": "https://mail.google.com",
    "email": "https://mail.google.com",
    "mail": "https://mail.google.com",
    "outlook": "https://outlook.live.com",
    "hotmail": "https://outlook.live.com",
    "whatsapp": "https://web.whatsapp.com",
    "telegram": "https://web.telegram.org",
    "discord": "https://discord.com/app",
    "slack": "https://slack.com",
    "skype": "https://web.skype.com",
    "zoom": "https://zoom.us",
    "teams": "https://teams.microsoft.com",
    
    # Entertainment & Streaming
    "netflix": "https://netflix.com",
    "prime video": "https://primevideo.com",
    "amazon prime": "https://primevideo.com",
    "hotstar": "https://hotstar.com",
    "disney plus": "https://disneyplus.com",
    "hulu": "https://hulu.com",
    "twitch": "https://twitch.tv",
    "spotify": "https://open.spotify.com",
    "soundcloud": "https://soundcloud.com",
    "apple music": "https://music.apple.com",
    "crunchyroll": "https://crunchyroll.com",
    "imdb": "https://imdb.com",
    "rotten tomatoes": "https://rottentomatoes.com",
    
    # Shopping
    "amazon": "https://amazon.com",
    "flipkart": "https://flipkart.com",
    "ebay": "https://ebay.com",
    "myntra": "https://myntra.com",
    "aliexpress": "https://aliexpress.com",
    "etsy": "https://etsy.com",
    
    # Development & Tech
    "github": "https://github.com",
    "git hub": "https://github.com",
    "gitlab": "https://gitlab.com",
    "bitbucket": "https://bitbucket.org",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
    "codepen": "https://codepen.io",
    "replit": "https://replit.com",
    "kaggle": "https://kaggle.com",
    "leetcode": "https://leetcode.com",
    "hackerrank": "https://hackerrank.com",
    "geeksforgeeks": "https://geeksforgeeks.org",
    "w3schools": "https://w3schools.com",
    "mdn": "https://developer.mozilla.org",
    "npm": "https://npmjs.com",
    "pypi": "https://pypi.org",
    
    # Productivity
    "drive": "https://drive.google.com",
    "google drive": "https://drive.google.com",
    "dropbox": "https://dropbox.com",
    "onedrive": "https://onedrive.com",
    "docs": "https://docs.google.com",
    "google docs": "https://docs.google.com",
    "sheets": "https://sheets.google.com",
    "google sheets": "https://sheets.google.com",
    "notion": "https://notion.so",
    "trello": "https://trello.com",
    "asana": "https://asana.com",
    "jira": "https://atlassian.com/software/jira",
    "figma": "https://figma.com",
    "canva": "https://canva.com",
    
    # News & Information
    "wikipedia": "https://wikipedia.org",
    "wiki": "https://wikipedia.org",
    "bbc": "https://bbc.com",
    "cnn": "https://cnn.com",
    "news": "https://news.google.com",
    "google news": "https://news.google.com",
    "times of india": "https://timesofindia.com",
    "ndtv": "https://ndtv.com",
    
    # Education
    "coursera": "https://coursera.org",
    "udemy": "https://udemy.com",
    "edx": "https://edx.org",
    "khan academy": "https://khanacademy.org",
    "skillshare": "https://skillshare.com",
    "duolingo": "https://duolingo.com",
    
    # AI & Tools
    "chatgpt": "https://chat.openai.com",
    "chat gpt": "https://chat.openai.com",
    "openai": "https://openai.com",
    "claude": "https://claude.ai",
    "gemini": "https://gemini.google.com",
    "midjourney": "https://midjourney.com",
    "perplexity": "https://perplexity.ai",
    
    # Finance
    "paypal": "https://paypal.com",
    "paytm": "https://paytm.com",
    "gpay": "https://pay.google.com",
    "google pay": "https://pay.google.com",
    
    # Misc
    "weather": "https://weather.com",
    "maps": "https://maps.google.com",
    "google maps": "https://maps.google.com",
    "translate": "https://translate.google.com",
    "calendar": "https://calendar.google.com",
    "photos": "https://photos.google.com",
}


def handle_open_website(target: str) -> None:
    """Handle opening a website."""
    if not target:
        speak("Sure! Which website would you like me to open for you?")
        return
    
    # Normalize target
    target_lower = target.lower().strip()
    
    # Friendly, varied responses
    responses = [
        f"Opening {target_lower.title()} for you.",
        f"Sure thing! Here's {target_lower.title()}.",
        f"Got it! Pulling up {target_lower.title()} now.",
        f"On it! Loading {target_lower.title()}."
    ]
    
    if target_lower in WEBSITE_URLS:
        speak(random.choice(responses))
        webbrowser.open(WEBSITE_URLS[target_lower])
    else:
        # Try to construct URL
        speak(f"Let me open {target} for you.")
        if "." in target:
            webbrowser.open(f"https://{target}")
        else:
            webbrowser.open(f"https://{target}.com")


# =============================================================================
# APPLICATION HANDLERS
# =============================================================================

# Application command mapping - expanded with speech recognition variations
APP_COMMANDS = {
    "notepad": (["notepad.exe"], "Notepad"),
    "note pad": (["notepad.exe"], "Notepad"),  # speech variation
    "calculator": (["calc.exe"], "Calculator"),
    "calc": (["calc.exe"], "Calculator"),
    "paint": (["mspaint.exe"], "Paint"),
    "settings": ("start ms-settings:", "Windows Settings"),
    "task manager": (["taskmgr.exe"], "Task Manager"),
    "task manger": (["taskmgr.exe"], "Task Manager"),  # speech variation
    "control panel": (["control.exe"], "Control Panel"),
    "control penal": (["control.exe"], "Control Panel"),  # speech variation
    "file explorer": (["explorer.exe"], "File Explorer"),
    "file explore": (["explorer.exe"], "File Explorer"),  # speech variation
    "explorer": (["explorer.exe"], "File Explorer"),
    # File aliases - common speech patterns
    "files": (["explorer.exe"], "File Explorer"),
    "my files": (["explorer.exe"], "File Explorer"),
    "my folder": (["explorer.exe"], "File Explorer"),
    "folder": (["explorer.exe"], "File Explorer"),
    "folders": (["explorer.exe"], "File Explorer"),
    "file manager": (["explorer.exe"], "File Explorer"),
    "this pc": (["explorer.exe", "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}"], "This PC"),
    "my computer": (["explorer.exe", "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}"], "This PC"),
    "my pc": (["explorer.exe", "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}"], "This PC"),
    "computer": (["explorer.exe"], "File Explorer"),
    # Desktop folders
    "downloads": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Downloads"', "Downloads"),
    "documents": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Documents"', "Documents"),
    "desktop": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Desktop"', "Desktop"),
    "pictures": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Pictures"', "Pictures"),
    "videos": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Videos"', "Videos"),
    "music": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Music"', "Music"),
    # Command line tools
    "cmd": (["cmd.exe"], "Command Prompt"),
    "command prompt": (["cmd.exe"], "Command Prompt"),
    "terminal": (["powershell.exe"], "PowerShell"),
    "powershell": (["powershell.exe"], "PowerShell"),
    "power shell": (["powershell.exe"], "PowerShell"),  # speech variation
}

# Apps that need os.system("start ...") - with speech variations
APP_START_COMMANDS = {
    "chrome": ("start chrome", "Google Chrome"),
    "google chrome": ("start chrome", "Google Chrome"),
    "edge": ("start msedge", "Microsoft Edge"),
    "microsoft edge": ("start msedge", "Microsoft Edge"),
    "firefox": ("start firefox", "Firefox"),
    "brave": ("start brave", "Brave Browser"),
    "opera": ("start opera", "Opera Browser"),
    "word": ("start winword", "Microsoft Word"),
    "microsoft word": ("start winword", "Microsoft Word"),
    "excel": ("start excel", "Microsoft Excel"),
    "microsoft excel": ("start excel", "Microsoft Excel"),
    "powerpoint": ("start powerpnt", "Microsoft PowerPoint"),
    "power point": ("start powerpnt", "Microsoft PowerPoint"),  # speech variation
    "ppt": ("start powerpnt", "Microsoft PowerPoint"),
    "vscode": ("start code", "Visual Studio Code"),
    "vs code": ("start code", "Visual Studio Code"),
    "v s code": ("start code", "Visual Studio Code"),  # speech variation
    "vs cold": ("start code", "Visual Studio Code"),  # speech variation
    "visual studio code": ("start code", "Visual Studio Code"),
    "discord": ("start discord:", "Discord"),
    "dis cord": ("start discord:", "Discord"),  # speech variation
    "telegram": ("start telegram:", "Telegram"),
    "slack": ("start slack:", "Slack"),
    "zoom": ("start zoommtg:", "Zoom"),
    "teams": ("start msteams:", "Microsoft Teams"),
    "microsoft teams": ("start msteams:", "Microsoft Teams"),
    "obs": ("start obs64", "OBS Studio"),
    "obs studio": ("start obs64", "OBS Studio"),
    "steam": ("start steam:", "Steam"),
    "vlc": ("start vlc", "VLC Media Player"),
    "spotify": ("start spotify:", "Spotify"),
    # Creative & Media
    "photoshop": ("start photoshop", "Adobe Photoshop"),
    "adobe photoshop": ("start photoshop", "Adobe Photoshop"),
    "illustrator": ("start illustrator", "Adobe Illustrator"),
    "premiere": ("start premiere", "Adobe Premiere Pro"),
    "premiere pro": ("start premiere", "Adobe Premiere Pro"),
    "after effects": ("start afterfx", "Adobe After Effects"),
    "audacity": ("start audacity", "Audacity"),
    "gimp": ("start gimp", "GIMP"),
    "blender": ("start blender", "Blender"),
    "davinci resolve": ("start resolve", "DaVinci Resolve"),
    "clipchamp": ("start ms-clipchamp:", "Clipchamp"),
    # Games & Launchers
    "epic games": ("start com.epicgames.launcher:", "Epic Games Launcher"),
    "epic": ("start com.epicgames.launcher:", "Epic Games Launcher"),
    "origin": ("start origin:", "EA Origin"),
    "ea": ("start origin:", "EA Origin"),
    "ubisoft": ("start uplay:", "Ubisoft Connect"),
    "uplay": ("start uplay:", "Ubisoft Connect"),
    "battle net": ("start battlenet:", "Battle.net"),
    "battlenet": ("start battlenet:", "Battle.net"),
    "minecraft": ("start minecraft:", "Minecraft"),
    "gog": ("start goggalaxy:", "GOG Galaxy"),
    # Development
    "android studio": ("start studio64", "Android Studio"),
    "visual studio": ("start devenv", "Visual Studio"),
    "sublime": ("start sublime_text", "Sublime Text"),
    "sublime text": ("start sublime_text", "Sublime Text"),
    "atom": ("start atom", "Atom"),
    "pycharm": ("start pycharm64", "PyCharm"),
    "intellij": ("start idea64", "IntelliJ IDEA"),
    "webstorm": ("start webstorm64", "WebStorm"),
    "postman": ("start postman", "Postman"),
    "git bash": ("start git-bash", "Git Bash"),
    "docker": ("start docker", "Docker Desktop"),
    "wsl": ("start wsl", "Windows Subsystem for Linux"),
    # Utilities
    "snipping tool": ("start ms-screenclip:", "Snipping Tool"),
    "snip": ("start ms-screenclip:", "Snipping Tool"),
    "magnifier": ("start magnify", "Magnifier"),
    "sticky notes": ("start ms-stickynotes:", "Sticky Notes"),
    "sticky": ("start ms-stickynotes:", "Sticky Notes"),
    "clock": ("start ms-clock:", "Alarms & Clock"),
    "alarm": ("start ms-clock:", "Alarms & Clock"),
    "timer": ("start ms-clock:", "Alarms & Clock"),
    "calendar app": ("start outlookcal:", "Calendar"),
    "mail app": ("start outlookmail:", "Mail"),
    "store": ("start ms-windows-store:", "Microsoft Store"),
    "microsoft store": ("start ms-windows-store:", "Microsoft Store"),
    "xbox": ("start xbox:", "Xbox"),
    "movies": ("start mswindowsvideo:", "Movies & TV"),
    "groove": ("start mswindowsmusic:", "Groove Music"),
    "photos app": ("start ms-photos:", "Photos"),
    "camera": ("start microsoft.windows.camera:", "Camera"),
    "weather app": ("start bingweather:", "Weather"),
    "news app": ("start bingnews:", "News"),
    "maps app": ("start bingmaps:", "Maps"),
    # Browsers
    "tor": ("start torbrowser", "Tor Browser"),
    "vivaldi": ("start vivaldi", "Vivaldi"),
    "waterfox": ("start waterfox", "Waterfox"),
    # Communication
    "whatsapp desktop": ("start whatsapp:", "WhatsApp"),
    "signal": ("start signal:", "Signal"),
    "viber": ("start viber:", "Viber"),
    "messenger": ("start messenger:", "Facebook Messenger"),
    # Misc
    "notepad++": ("start notepad++", "Notepad++"),
    "notepad plus": ("start notepad++", "Notepad++"),
    "winrar": ("start winrar", "WinRAR"),
    "7zip": ("start 7zFM", "7-Zip"),
    "seven zip": ("start 7zFM", "7-Zip"),
}

# Process names for closing apps
APP_PROCESS_NAMES = {
    "notepad": "notepad.exe",
    "calculator": "CalculatorApp.exe",
    "calc": "CalculatorApp.exe",
    "paint": "mspaint.exe",
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "firefox": "firefox.exe",
    "edge": "msedge.exe",
    "microsoft edge": "msedge.exe",
    "word": "WINWORD.EXE",
    "microsoft word": "WINWORD.EXE",
    "excel": "EXCEL.EXE",
    "microsoft excel": "EXCEL.EXE",
    "powerpoint": "POWERPNT.EXE",
    "ppt": "POWERPNT.EXE",
    "spotify": "Spotify.exe",
    "discord": "Discord.exe",
    "slack": "slack.exe",
    "teams": "Teams.exe",
    "microsoft teams": "Teams.exe",
    "zoom": "Zoom.exe",
    "vlc": "vlc.exe",
    "vscode": "Code.exe",
    "vs code": "Code.exe",
    "visual studio code": "Code.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "task manager": "Taskmgr.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "powershell": "powershell.exe",
    "terminal": "WindowsTerminal.exe",
}


def handle_open_application(target: str) -> None:
    """Handle opening an application."""
    if not target:
        speak("Sure! Which app would you like me to open?")
        return
    
    target_lower = target.lower().strip()
    
    # Friendly, varied responses
    def get_open_response(name):
        responses = [
            f"Opening {name} for you.",
            f"Sure! Here's {name}.",
            f"Got it! Launching {name} now.",
            f"Alright, starting up {name}."
        ]
        return random.choice(responses)
    
    # Check subprocess-based apps
    if target_lower in APP_COMMANDS:
        cmd, name = APP_COMMANDS[target_lower]
        speak(get_open_response(name))
        if isinstance(cmd, list):
            subprocess.Popen(cmd)
        else:
            os.system(cmd)
        return
    
    # Check start-command apps
    if target_lower in APP_START_COMMANDS:
        cmd, name = APP_START_COMMANDS[target_lower]
        speak(get_open_response(name))
        os.system(cmd)
        return
    
    # Special cases
    if "download" in target_lower:
        speak("Here are your downloads!")
        downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
        subprocess.Popen(["explorer.exe", downloads_path])
        return
    
    if "document" in target_lower:
        speak("Opening your Documents folder for you.")
        documents_path = os.path.join(os.path.expanduser("~"), "Documents")
        subprocess.Popen(["explorer.exe", documents_path])
        return
    
    if "desktop" in target_lower:
        speak("Here's your Desktop.")
        desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
        subprocess.Popen(["explorer.exe", desktop_path])
        return
    
    if "project" in target_lower:
        project_name = target_lower.replace("project", "").strip()
        if project_name:
            project_path = os.path.join("D:\\Projects", project_name)
            if os.path.exists(project_path):
                speak(f"Opening project {project_name}.")
                subprocess.Popen(["explorer.exe", project_path])
            else:
                speak(f"Project {project_name} not found.")
        else:
            speak("Opening Projects folder.")
            subprocess.Popen(["explorer.exe", "D:\\Projects"])
        return
    
    # Unknown app
    speak(f"I don't know how to open {target} yet.")


def handle_close_application(target: str) -> None:
    """Handle closing an application."""
    if not target:
        speak("Which application would you like me to close?")
        return
    
    target_lower = target.lower().strip()
    
    if target_lower in APP_PROCESS_NAMES:
        process_name = APP_PROCESS_NAMES[target_lower]
        speak(f"Closing {target_lower}.")
        os.system(f"taskkill /f /im {process_name} >nul 2>&1")
    else:
        # Try direct process name
        speak(f"Trying to close {target}.")
        result = os.system(f"taskkill /f /im {target}.exe >nul 2>&1")
        if result != 0:
            speak(f"Could not find {target} running.")


# =============================================================================
# SEARCH HANDLERS
# =============================================================================

def handle_search_google(query: str) -> None:
    """Handle Google search."""
    if not query:
        speak("What would you like me to search for?")
        return
    
    responses = [
        f"Let me search for {query}.",
        f"Searching for {query} now.",
        f"Looking up {query} for you."
    ]
    speak(random.choice(responses))
    webbrowser.open(f"https://google.com/search?q={query}")


def handle_search_youtube(query: str) -> None:
    """Handle YouTube search."""
    if not query:
        speak("What would you like me to find on YouTube?")
        return
    
    responses = [
        f"Searching YouTube for {query}.",
        f"Looking for {query} on YouTube.",
        f"Let me find {query} on YouTube for you."
    ]
    speak(random.choice(responses))
    webbrowser.open(f"https://youtube.com/results?search_query={query}")


# =============================================================================
# VOLUME CONTROL HANDLERS
# =============================================================================

def handle_volume_up() -> None:
    """Increase system volume."""
    responses = ["Turning it up.", "Here you go, a bit louder.", "Volume up."]
    speak(random.choice(responses))
    os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]175)"')


def handle_volume_down() -> None:
    """Decrease system volume."""
    responses = ["Turning it down.", "A bit quieter now.", "Volume down."]
    speak(random.choice(responses))
    os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]174)"')


def handle_volume_mute() -> None:
    """Mute system volume."""
    speak("Muted.")
    os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"')


def handle_volume_unmute() -> None:
    """Unmute system volume."""
    speak("Unmuted.")
    os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"')


# =============================================================================
# BRIGHTNESS CONTROL HANDLERS
# =============================================================================

def handle_brightness_up() -> None:
    """Increase screen brightness."""
    speak("Increasing brightness.")
    os.system('powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, [Math]::Min(100, (Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness + 10))"')


def handle_brightness_down() -> None:
    """Decrease screen brightness."""
    speak("Decreasing brightness.")
    os.system('powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, [Math]::Max(0, (Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness - 10))"')


# =============================================================================
# BROWSER CONTROL HANDLERS
# =============================================================================

def handle_browser_control(action: str) -> None:
    """Handle browser tab/window controls."""
    actions = {
        "close_tab": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^w\')"', "Closing current tab."),
        "new_tab": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^t\')"', "Opening new tab."),
        "next_tab": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^{TAB}\')"', "Switching to next tab."),
        "prev_tab": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^+{TAB}\')"', "Switching to previous tab."),
        "refresh": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'{F5}\')"', "Refreshing page."),
        "back": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'%{LEFT}\')"', "Going back."),
        "forward": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'%{RIGHT}\')"', "Going forward."),
        "close_window": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'%{F4}\')"', "Closing current window."),
    }
    
    if action in actions:
        cmd, response = actions[action]
        speak(response)
        os.system(cmd)
    else:
        speak("I'm not sure how to do that browser action.")


# =============================================================================
# SCREEN CONTROL HANDLERS
# =============================================================================

def handle_screen_control(action: str) -> None:
    """Handle screen controls (lock, screenshot, minimize, etc.)."""
    actions = {
        "lock": ("rundll32.exe user32.dll,LockWorkStation", "Locking your screen now."),
        "screenshot": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^#{s}\')"', "Taking a screenshot for you."),
        "show_desktop": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#d\')"', "Done! All windows minimized."),
        "maximize": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#{UP}\')"', "Window maximized."),
        "minimize": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#{DOWN}\')"', "Window minimized."),
        "fullscreen": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'{F11}\')"', "Switching to full screen."),
    }
    
    if action in actions:
        cmd, response = actions[action]
        speak(response)
        os.system(cmd)
    else:
        speak("I'm not sure how to do that screen action.")


# =============================================================================
# MEDIA CONTROL HANDLERS
# =============================================================================

def handle_media_play() -> None:
    """Play/resume media using system media keys."""
    responses = ["Playing!", "Resuming playback.", "Music on!"]
    speak(random.choice(responses))
    os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]179)"')

def handle_media_pause() -> None:
    """Pause media using system media keys."""
    responses = ["Paused.", "Music paused.", "Got it, pausing."]
    speak(random.choice(responses))
    os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]179)"')

def handle_media_next() -> None:
    """Skip to next track using system media keys."""
    responses = ["Skipping to next.", "Next track!", "On to the next one."]
    speak(random.choice(responses))
    os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]176)"')

def handle_media_previous() -> None:
    """Go to previous track using system media keys."""
    responses = ["Going back.", "Previous track.", "Back to the last one."]
    speak(random.choice(responses))
    os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]177)"')

def handle_spotify_play() -> None:
    """Open Spotify and start playing."""
    speak("Opening Spotify! Your music will play in a moment.")
    os.system("start spotify:")
    import time
    time.sleep(2)  # Wait for Spotify to open
    # Send play command
    os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]179)"')


# =============================================================================
# TAB FINDING HANDLER
# =============================================================================

def handle_find_tab(query: str = None) -> None:
    """Open Chrome's tab search feature (Ctrl+Shift+A)."""
    speak("Opening tab search. You can type to find your tab.")
    # Chrome's built-in tab search
    os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^+a\')"')


# =============================================================================
# TIME/DATE HANDLERS
# =============================================================================

def handle_get_time() -> None:
    """Tell the current time."""
    current_time = datetime.datetime.now().strftime("%I:%M %p")
    responses = [
        f"It's {current_time}.",
        f"The time is {current_time}.",
        f"Right now it's {current_time}."
    ]
    speak(random.choice(responses))


def handle_get_date() -> None:
    """Tell the current date."""
    current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
    responses = [
        f"Today is {current_date}.",
        f"It's {current_date}."
    ]
    speak(random.choice(responses))


# =============================================================================
# IDENTITY & HELP HANDLERS
# =============================================================================

def handle_assistant_identity() -> None:
    """Respond to identity questions."""
    responses = [
        "Hey! I'm Titan, your personal voice assistant. I'm here to help you get things done on your PC.",
        "I'm Titan! Think of me as your helpful computer companion.",
        "I'm Titan, your voice assistant. I'm here to make your life a bit easier!"
    ]
    speak(random.choice(responses))


def handle_help_request() -> None:
    """Provide help information."""
    speak("I can help with lots of things! Opening websites and apps, controlling volume and music, taking screenshots, searching the web, and much more. Just tell me what you need!")


# =============================================================================
# CONVERSATIONAL HANDLERS
# =============================================================================

def handle_conversational(text: str) -> None:
    """Handle conversational responses."""
    text_lower = text.lower()
    
    # Greetings
    if "how are you" in text_lower:
        speak("I'm doing well, thank you for asking. How can I assist you?")
    elif "good morning" in text_lower:
        speak("Good morning! How can I help you today?")
    elif "good afternoon" in text_lower:
        speak("Good afternoon! What can I do for you?")
    elif "good evening" in text_lower:
        speak("Good evening! How may I assist you?")
    elif "good night" in text_lower:
        speak("Good night! Have a restful sleep.")
    elif "thank you" in text_lower or "thanks" in text_lower:
        speak("You're welcome.")
    elif "hello" in text_lower or "hi" in text_lower:
        speak("Hello! How can I help you?")
    
    # Jokes - Expanded collection
    elif "joke" in text_lower:
        jokes = [
            # Programming jokes
            "Why do programmers prefer dark mode? Because light attracts bugs.",
            "I would tell you a joke about UDP, but you might not get it.",
            "Why was the computer cold? It left its Windows open.",
            "There are only 10 types of people: those who understand binary, and those who don't.",
            "A SQL query walks into a bar, walks up to two tables and asks: Can I join you?",
            "Why do Java developers wear glasses? Because they don't C sharp.",
            "A programmer's wife asks: Can you go to the store and get some milk? And if they have eggs, get a dozen. He returns with 12 cartons of milk.",
            "Why do programmers hate nature? It has too many bugs.",
            "How many programmers does it take to change a light bulb? None, that's a hardware problem.",
            # General jokes
            "Why don't scientists trust atoms? Because they make up everything.",
            "I told my computer I needed a break. Now it won't stop sending me vacation ads.",
            "Why did the scarecrow win an award? He was outstanding in his field.",
            "I'm reading a book about anti-gravity. It's impossible to put down.",
            "Why don't eggs tell jokes? They'd crack each other up.",
            "What do you call a fake noodle? An impasta.",
            "Why did the bicycle fall over? It was two tired.",
            "I used to hate facial hair, but then it grew on me.",
            "What do you call a bear with no teeth? A gummy bear.",
            "Why can't you hear a pterodactyl going to the bathroom? Because the P is silent.",
            "I'm on a seafood diet. I see food and I eat it.",
        ]
        speak(random.choice(jokes))
    
    # Facts - Expanded collection
    elif "fact" in text_lower or "tell me something" in text_lower or "interesting" in text_lower:
        facts = [
            # Science facts
            "Did you know? Honey never spoils. 3000-year-old honey from Egyptian tombs was still edible.",
            "Octopuses have three hearts and blue blood.",
            "A day on Venus is longer than a year on Venus.",
            "Bananas are berries, but strawberries aren't.",
            "The human brain uses about 20% of the body's energy.",
            "Light takes 8 minutes to travel from the Sun to Earth.",
            "There are more stars in the universe than grains of sand on Earth.",
            "Water can boil and freeze at the same time under the right conditions. It's called the triple point.",
            # Tech facts
            "The first computer programmer was Ada Lovelace, in the 1840s.",
            "The first 1GB hard drive weighed 550 pounds and cost $40,000.",
            "Email is older than the World Wide Web.",
            "The first computer mouse was made of wood.",
            "More than 6,000 new computer viruses are released every month.",
            # Random interesting facts
            "Cows have best friends and get stressed when separated.",
            "A group of flamingos is called a 'flamboyance'.",
            "The inventor of the Pringles can is buried in one.",
            "Dolphins have names for each other.",
            "Scotland's national animal is the unicorn.",
            "A jiffy is an actual unit of time: one trillionth of a second.",
            "The shortest war in history lasted 38 minutes.",
        ]
        speak(random.choice(facts))
    
    # Motivational quotes - NEW
    elif "motivate" in text_lower or "motivation" in text_lower or "inspire" in text_lower or "quote" in text_lower:
        quotes = [
            "The only way to do great work is to love what you do. Steve Jobs.",
            "Believe you can and you're halfway there.",
            "It does not matter how slowly you go as long as you do not stop.",
            "Success is not final, failure is not fatal. It's the courage to continue that counts.",
            "The future belongs to those who believe in the beauty of their dreams.",
            "Don't watch the clock. Do what it does. Keep going.",
            "You are never too old to set another goal or to dream a new dream.",
            "The best time to plant a tree was 20 years ago. The second best time is now.",
            "Your limitation is only your imagination.",
            "Push yourself, because no one else is going to do it for you.",
        ]
        speak(random.choice(quotes))
    
    # Riddles - NEW
    elif "riddle" in text_lower:
        riddles = [
            "Here's a riddle: What has keys but no locks, space but no room, and you can enter but can't go inside? A keyboard!",
            "Riddle time: I speak without a mouth and hear without ears. I have no body, but I come alive with the wind. What am I? An echo!",
            "Try this: The more you take, the more you leave behind. What am I? Footsteps!",
            "Riddle: What can travel around the world while staying in a corner? A stamp!",
            "Here's one: What has a head and a tail but no body? A coin!",
            "Riddle me this: I have cities, but no houses. I have mountains, but no trees. I have water, but no fish. What am I? A map!",
        ]
        speak(random.choice(riddles))
    
    # Compliments for user - NEW  
    elif "compliment" in text_lower or "say something nice" in text_lower:
        compliments = [
            "You're doing amazing! Keep up the great work.",
            "You have a brilliant mind. I can tell by the questions you ask.",
            "The world is better with you in it.",
            "You're more capable than you give yourself credit for.",
            "Your curiosity is inspiring!",
            "You're the kind of person everyone wants on their team.",
        ]
        speak(random.choice(compliments))
    
    # Fun facts about the user's computer - NEW
    elif "tell me about my computer" in text_lower or "system info" in text_lower:
        import platform
        speak(f"You're running {platform.system()} {platform.release()}. Your processor is {platform.processor() or 'ready to go'}. Looking good!")
    
    # Magic 8-ball style - NEW
    elif "should i" in text_lower or "will i" in text_lower or "is it" in text_lower or "magic" in text_lower:
        answers = [
            "Signs point to yes!",
            "Without a doubt.",
            "Outlook not so good.",
            "Ask again later.",
            "My sources say no.",
            "Most likely.",
            "Concentrate and ask again.",
            "Yes, definitely!",
            "Better not tell you now.",
            "It is certain.",
        ]
        speak(random.choice(answers))
    
    # Compliments received
    elif "awesome" in text_lower or "amazing" in text_lower or "good job" in text_lower or "love you" in text_lower:
        responses = [
            "Thank you! That means a lot.",
            "You're too kind. I'm just happy to help.",
            "Aww, thanks! You're pretty great yourself.",
            "I appreciate that! You made my day.",
        ]
        speak(random.choice(responses))
    
    # Identity questions
    elif "who made you" in text_lower or "who created you" in text_lower:
        speak("I was created to be your personal voice assistant, Titan. My development is ongoing.")
    elif "are you real" in text_lower or "are you a robot" in text_lower or "are you human" in text_lower:
        speak("I am Titan, an AI voice assistant. I'm not human, but I'm here to help you like one.")
    elif "how old are you" in text_lower or "your age" in text_lower:
        speak("I'm as old as our conversations! Every interaction helps me grow.")
    elif "what can you do" in text_lower or "your abilities" in text_lower:
        speak("I can open apps and websites, control volume and brightness, play music, search the web, tell jokes and facts, and much more. Just ask!")
    
    # Boredom / Entertainment suggestions
    elif "bored" in text_lower:
        suggestions = [
            "How about I open YouTube for some entertainment?",
            "Want to hear a joke? Or maybe a fun fact?",
            "I could play some music to liven things up!",
            "How about I search for something interesting for you?",
        ]
        speak(random.choice(suggestions))
    elif "tired" in text_lower:
        speak("Maybe it's time for a break. Would you like me to play some relaxing music?")
    
    # What's up
    elif "what's up" in text_lower or "whats up" in text_lower or "how's it going" in text_lower:
        responses = [
            "All systems are running smoothly. How can I help?",
            "I'm ready and waiting for your commands.",
            "Everything is good on my end. What do you need?",
            "Living the dream! What can I do for you?",
        ]
        speak(random.choice(responses))
    
    # Weather (not implemented)
    elif "weather" in text_lower:
        speak("I don't have access to weather data yet, but you can ask me to search for it.")
    
    # Reminder (not implemented)
    elif "reminder" in text_lower or "remind me" in text_lower:
        speak("Reminder functionality is not available yet. It's on my to-do list for future updates.")
    
    # Fallback
    else:
        speak("I'm not sure how to respond to that. Try asking me to do something specific.")


# =============================================================================
# MAIN COMMAND PROCESSOR (NLU-BASED)
# =============================================================================

def process_command(command: str):
    """
    Process a voice command using the NLU pipeline.
    
    Pipeline Flow:
    1. Run command through NLU pipeline (normalize, resolve, detect intent)
    2. Route to appropriate handler based on intent
    3. Execute action and respond
    
    Returns:
        "EXIT_COMMAND" - to exit the assistant
        "ADMIN_AUTH_REQUIRED" - admin authentication needed
        None - normal command processed
    """
    if not command:
        return None
    
    print(f"\n[Command]: {command}")
    
    # Run through NLU pipeline
    result = process_nlu(command, WAKE_WORD_VARIATIONS)
    print(f"[NLU]: {result}")
    
    # Route based on intent
    intent = result.intent
    
    # --- EXIT ---
    if intent == Intent.EXIT_ASSISTANT:
        speak("Goodbye! Shutting down.")
        return "EXIT_COMMAND"
    
    # --- ADMIN (blocked) ---
    if intent == Intent.ADMIN_COMMAND:
        print(f"[DEBUG] Admin command detected: '{result.normalized}'")
        speak("This action requires admin access.")
        return "ADMIN_AUTH_REQUIRED"
    
    # --- IDENTITY ---
    if intent == Intent.ASSISTANT_IDENTITY:
        handle_assistant_identity()
        return None
    
    # --- HELP ---
    if intent == Intent.HELP_REQUEST:
        handle_help_request()
        return None
    
    # --- OPEN WEBSITE ---
    if intent == Intent.OPEN_WEBSITE:
        handle_open_website(result.target)
        return None
    
    # --- OPEN APPLICATION ---
    if intent == Intent.OPEN_APPLICATION:
        handle_open_application(result.target)
        return None
    
    # --- CLOSE APPLICATION ---
    if intent == Intent.CLOSE_APPLICATION:
        handle_close_application(result.target)
        return None
    
    # --- SEARCH GOOGLE ---
    if intent == Intent.SEARCH_GOOGLE:
        handle_search_google(result.query)
        return None
    
    # --- SEARCH YOUTUBE ---
    if intent == Intent.SEARCH_YOUTUBE:
        handle_search_youtube(result.query)
        return None
    
    # --- VOLUME CONTROL ---
    if intent == Intent.CONTROL_VOLUME_UP:
        handle_volume_up()
        return None
    
    if intent == Intent.CONTROL_VOLUME_DOWN:
        handle_volume_down()
        return None
    
    if intent == Intent.CONTROL_VOLUME_MUTE:
        handle_volume_mute()
        return None
    
    if intent == Intent.CONTROL_VOLUME_UNMUTE:
        handle_volume_unmute()
        return None
    
    # --- BRIGHTNESS CONTROL ---
    if intent == Intent.CONTROL_BRIGHTNESS_UP:
        handle_brightness_up()
        return None
    
    if intent == Intent.CONTROL_BRIGHTNESS_DOWN:
        handle_brightness_down()
        return None
    
    # --- BROWSER CONTROL ---
    if intent == Intent.BROWSER_CONTROL:
        handle_browser_control(result.extra)
        return None
    
    # --- SCREEN CONTROL ---
    if intent == Intent.SCREEN_CONTROL:
        handle_screen_control(result.extra)
        return None
    
    # --- MEDIA CONTROL ---
    if intent == Intent.MEDIA_PLAY:
        # Check if Spotify is mentioned - use special handler
        if "spotify" in result.normalized:
            handle_spotify_play()
        else:
            handle_media_play()
        return None
    
    if intent == Intent.MEDIA_PAUSE:
        handle_media_pause()
        return None
    
    if intent == Intent.MEDIA_NEXT:
        handle_media_next()
        return None
    
    if intent == Intent.MEDIA_PREVIOUS:
        handle_media_previous()
        return None
    
    # --- FIND TAB ---
    if intent == Intent.FIND_TAB:
        handle_find_tab(result.query)
        return None
    
    # --- TIME ---
    if intent == Intent.GET_TIME:
        handle_get_time()
        return None
    
    # --- DATE ---
    if intent == Intent.GET_DATE:
        handle_get_date()
        return None
    
    # --- CONVERSATIONAL ---
    if intent == Intent.CONVERSATIONAL:
        handle_conversational(result.normalized)
        return None
    
    # --- NEW: GREETING WITH TIME OF DAY ---
    if intent == Intent.GREETING:
        greetings = {
            "morning": ["Good morning! Hope you have a great day ahead.", "Morning! What can I do for you?"],
            "afternoon": ["Good afternoon! How can I help?", "Afternoon! What do you need?"],
            "evening": ["Good evening! How can I assist you?", "Evening! What can I do for you?"],
            "night": ["Good night! Sleep well.", "Night! Rest up!"]
        }
        time_of_day = result.extra or "morning"
        speak(random.choice(greetings.get(time_of_day, greetings["morning"])))
        return None
    
    # --- NEW: THANKS RESPONSE ---
    if intent == Intent.THANKS_RESPONSE:
        responses = [
            "You're welcome!", "Happy to help!", "Anytime!", "No problem at all!",
            "Glad I could help!", "My pleasure!"
        ]
        speak(random.choice(responses))
        return None
    
    # --- NEW: SUGGEST ENTERTAINMENT ---
    if intent == Intent.SUGGEST_ENTERTAINMENT:
        suggestions = [
            "How about some music? I can play something for you.",
            "Want me to open YouTube? There's always something interesting there.",
            "Maybe take a break and watch some videos? Just say 'open YouTube'.",
            "How about I put on some music to change the mood?"
        ]
        speak(random.choice(suggestions))
        return None
    
    # --- NEW: OPEN YOUTUBE (implicit) ---
    if intent == Intent.OPEN_YOUTUBE:
        speak("Opening YouTube for you!")
        webbrowser.open("https://youtube.com")
        return None
    
    # --- SMART FALLBACK (Never fail!) ---
    # Use the NLU result's fallback_action to decide what to do
    if result.fallback_action == "clarify" and result.suggestions:
        # We found some keywords - ask for clarification
        if len(result.suggestions) >= 2:
            speak(f"Did you mean {result.suggestions[0]} or {result.suggestions[1]}?")
        else:
            speak(f"Did you mean {result.suggestions[0]}?")
    elif result.fallback_action == "search":
        # No keywords - offer to search
        speak(f"I'll look that up for you.")
        webbrowser.open(f"https://google.com/search?q={result.query or result.normalized}")
    else:
        # Last resort - still be helpful
        helpful_responses = [
            "I'm not quite sure what you need, but I'm here to help. Try saying 'help' to see what I can do.",
            "Let me know a bit more about what you need. I can open apps, control volume, search the web, and more.",
            "I want to help! Could you try rephrasing? For example, 'open YouTube' or 'increase volume'."
        ]
        speak(random.choice(helpful_responses))
    
    return None


# =============================================================================
# MAIN LOOP
# =============================================================================

def main():
    print("=== Voice Assistant with NLU Pipeline ===")
    print(f"Wake Word: '{WAKE_WORD}'")
    
    # Test TTS first
    test_tts()
    
    # Run microphone test
    if not test_microphone():
        print("\n[CRITICAL] Microphone not working. Please check:")
        print("  1. Is your microphone plugged in?")
        print("  2. Is it set as default in Windows Sound Settings?")
        print("  3. Is any other app using it exclusively?")
        input("\nPress Enter to try anyway, or Ctrl+C to exit...")
    
    print("\n=== Starting Assistant ===")
    print(f"Using microphone device: {MIC_DEVICE_INDEX}")
    recognizer = sr.Recognizer()
    
    with sr.Microphone(device_index=MIC_DEVICE_INDEX) as source:
        print("[Calibrating...] Please be quiet for 1 second...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        
        # Optimized settings for faster response
        recognizer.energy_threshold = max(400, recognizer.energy_threshold)
        recognizer.dynamic_energy_threshold = False
        recognizer.pause_threshold = 0.4  # Faster phrase detection
        recognizer.non_speaking_duration = 0.3  # Faster end-of-speech detection
        
        print(f"[Ready!] Threshold: {int(recognizer.energy_threshold)}")
        print(f"Say '{WAKE_WORD}' to activate. Dots = listening.\n")
        print(f"[DEBUG] Wake word variations: {WAKE_WORD_VARIATIONS}\n")
        
        while True:
            text = listen(recognizer, source, context="wake")
            
            # Check for wake word or any variation
            wake_detected = False
            if text:
                # First try exact/substring matches
                for variation in WAKE_WORD_VARIATIONS:
                    if variation in text:
                        wake_detected = True
                        print(f"[DEBUG] Wake word detected via: '{variation}'")
                        break
                
                # If no match, try fuzzy matching on each word
                if not wake_detected:
                    from nlu_pipeline import fuzzy_match
                    words = text.split()
                    for word in words:
                        # Check if any word sounds like "titan"
                        if fuzzy_match(word, "titan", threshold=0.6):
                            wake_detected = True
                            print(f"[DEBUG] Wake word fuzzy matched: '{word}' ≈ 'titan'")
                            break
            
            if wake_detected:
                greetings = ["Hey! What can I do for you?", "I'm here! How can I help?", "Yes? What do you need?"]
                speak(random.choice(greetings))
                
                # Enter conversation mode
                last_command_time = time.time()
                conversation_active = True
                
                while conversation_active:
                    # Check if timeout exceeded
                    elapsed = time.time() - last_command_time
                    remaining = CONVERSATION_TIMEOUT - elapsed
                    
                    if elapsed >= CONVERSATION_TIMEOUT:
                        speak("Going quiet for now. Just call me when you need me!")
                        print("[INFO] Conversation timeout - returning to wake word mode")
                        conversation_active = False
                        break
                    
                    # Show remaining time every minute (approximately)
                    if int(remaining) % 60 == 0 and int(remaining) > 0:
                        print(f"[INFO] Conversation mode active - {int(remaining // 60)} minutes remaining")
                    
                    command = listen(recognizer, source, context="command")
                    
                    if command:
                        # Reset timeout on valid command
                        last_command_time = time.time()
                        
                        # Check if user is calling wake word again (treat as new command)
                        is_wake_word = any(var in command for var in WAKE_WORD_VARIATIONS)
                        if is_wake_word:
                            # Remove wake word from command to get the actual command
                            actual_cmd = command
                            for var in WAKE_WORD_VARIATIONS:
                                actual_cmd = actual_cmd.replace(var, "").strip()
                            if actual_cmd:
                                command = actual_cmd
                            else:
                                speak("I'm right here! What do you need?")
                                continue
                        
                        result = process_command(command)
                        
                        # Handle admin authentication flow
                        if result == "ADMIN_AUTH_REQUIRED":
                            if authenticate_admin(recognizer, source):
                                speak("Admin verified. Command execution is still disabled.")
                                print("[DEBUG] Admin auth successful, but execution disabled")
                        
                        # Handle exit command
                        elif result == "EXIT_COMMAND":
                            print("\n[Exiting...]")
                            sys.exit(0)
                        
                        # Ask if there's anything else (keeps conversation flowing)
                        if result != "EXIT_COMMAND":
                            speak("Anything else?")
                    # If no command detected, just continue listening (dot printed in listen function)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[Goodbye!]")
        sys.exit(0)
