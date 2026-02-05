"""
Titan Voice Assistant - Desktop Application
============================================

A modern, visually stunning desktop GUI for the Titan voice assistant.
Built with CustomTkinter for a sleek, dark-mode experience.

Features:
- Animated microphone visualization
- Always-on-top floating window
- Compact mode option
- System tray integration
- Push-to-talk and always-listen modes
"""

import customtkinter as ctk
import threading
import queue
import time
import os
import sys
from PIL import Image, ImageDraw
from typing import Optional, Callable
import pystray
from pystray import MenuItem as item

# Import voice assistant components
import speech_recognition as sr
import pyttsx3
import webbrowser
import datetime
import subprocess
import random

# Import NLU Pipeline
from nlu_pipeline import process_nlu, Intent, NLUResult, extract_number

# Import for enhanced system control
try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
    PYCAW_AVAILABLE = True
except ImportError:
    PYCAW_AVAILABLE = False

try:
    import screen_brightness_control as sbc
    SBC_AVAILABLE = True
except ImportError:
    SBC_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

# =============================================================================
# CONFIGURATION
# =============================================================================

# Color scheme - Modern dark theme with accent colors
COLORS = {
    "bg_dark": "#0d1117",
    "bg_card": "#161b22",
    "bg_elevated": "#21262d",
    "border": "#30363d",
    "text_primary": "#f0f6fc",
    "text_secondary": "#8b949e",
    "text_muted": "#6e7681",
    "accent_blue": "#58a6ff",
    "accent_green": "#3fb950",
    "accent_purple": "#a371f7",
    "accent_red": "#f85149",
    "glow_blue": "#1f6feb",
}

# Wake word configuration
WAKE_WORD = "hey titan"
WAKE_WORD_VARIATIONS = [
    "hey titan", "hey tighten", "hey tyton", "hey tytan", "hey titam",
    "hey tight", "hey tie tan", "hey typing", "hey type in", "hey taipan",
    "a titan", "8 titan", "hey titan please", "hey titen", "hey taitin",
    "titan", "tytan", "tighten", "tyton", "titam", "typing", "taipan",
    "tight", "titen", "titan's", "titans", "title", "tie tan", "taitin",
    "fight in", "fighting", "heighten", "lighten", "frighten", "whiten",
    "tighton", "python", "triton", "brighton", "titan's", "tightest",
    "taitan", "taitin", "tie tun", "thai ten", "type on",
    "hey", "hay titan", "hi titan", "high titan", "i titan",
]

# Microphone device index
MIC_DEVICE_INDEX = 1

# Conversation timeout (seconds)
CONVERSATION_TIMEOUT = 300

# Admin authentication
ADMIN_PASSPHRASE = "titan authorize"
ADMIN_PASSPHRASE_VARIATIONS = [
    "titan authorize", "titan authorise", "titan authorized", "titan authorised",
    "titan authority", "titan authentic", "titan author", "titan offers",
    "tight and authorize", "tighten authorize", "type and authorize",
    "titan access", "titan admin"
]


# =============================================================================
# WEBSITE & APP MAPPINGS (from main.py)
# =============================================================================

WEBSITE_URLS = {
    # Search engines
    "google": "https://google.com",
    "bing": "https://bing.com",
    "duckduckgo": "https://duckduckgo.com",
    "yahoo": "https://yahoo.com",
    
    # Social media
    "youtube": "https://youtube.com",
    "yt": "https://youtube.com",
    "facebook": "https://facebook.com",
    "fb": "https://facebook.com",
    "instagram": "https://instagram.com",
    "insta": "https://instagram.com",
    "twitter": "https://twitter.com",
    "x": "https://twitter.com",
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
    "google meet": "https://meet.google.com",
    "meet": "https://meet.google.com",
    
    # Entertainment & Streaming (Web bypass - open in browser)
    "netflix": "https://netflix.com",
    "prime video": "https://primevideo.com",
    "amazon prime": "https://primevideo.com",
    "hotstar": "https://hotstar.com",
    "disney plus": "https://disneyplus.com",
    "disney+": "https://disneyplus.com",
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

# Apps that should bypass to web browser instead of desktop app
WEB_BYPASS_APPS = {
    "youtube", "yt", "netflix", "prime video", "amazon prime", 
    "disney plus", "disney+", "hotstar", "hulu"
}

APP_COMMANDS = {
    # System apps
    "notepad": (["notepad.exe"], "Notepad"),
    "note pad": (["notepad.exe"], "Notepad"),
    "calculator": (["calc.exe"], "Calculator"),
    "calc": (["calc.exe"], "Calculator"),
    "paint": (["mspaint.exe"], "Paint"),
    "settings": ("start ms-settings:", "Windows Settings"),
    "task manager": (["taskmgr.exe"], "Task Manager"),
    "control panel": (["control.exe"], "Control Panel"),
    "device manager": ("start devmgmt.msc", "Device Manager"),
    "disk cleanup": ("start cleanmgr", "Disk Cleanup"),
    "file explorer": (["explorer.exe"], "File Explorer"),
    "explorer": (["explorer.exe"], "File Explorer"),
    "files": (["explorer.exe"], "File Explorer"),
    "my files": (["explorer.exe"], "File Explorer"),
    "this pc": (["explorer.exe", "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}"], "This PC"),
    "my computer": (["explorer.exe", "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}"], "This PC"),
    "my pc": (["explorer.exe"], "File Explorer"),
    # Folders
    "downloads": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Downloads"', "Downloads"),
    "documents": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Documents"', "Documents"),
    "desktop": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Desktop"', "Desktop"),
    "pictures": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Pictures"', "Pictures"),
    "videos": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Videos"', "Videos"),
    "music": (f'explorer.exe "C:\\Users\\{os.getlogin()}\\Music"', "Music"),
    # Command line
    "cmd": (["cmd.exe"], "Command Prompt"),
    "command prompt": (["cmd.exe"], "Command Prompt"),
    "terminal": (["powershell.exe"], "PowerShell"),
    "powershell": (["powershell.exe"], "PowerShell"),
    "power shell": (["powershell.exe"], "PowerShell"),
}

APP_START_COMMANDS = {
    # Browsers
    "chrome": ("start chrome", "Google Chrome"),
    "google chrome": ("start chrome", "Google Chrome"),
    "edge": ("start msedge", "Microsoft Edge"),
    "microsoft edge": ("start msedge", "Microsoft Edge"),
    "firefox": ("start firefox", "Firefox"),
    "brave": ("start brave", "Brave Browser"),
    "opera": ("start opera", "Opera Browser"),
    "vivaldi": ("start vivaldi", "Vivaldi"),
    "tor": ("start torbrowser", "Tor Browser"),
    
    # Microsoft Office
    "word": ("start winword", "Microsoft Word"),
    "microsoft word": ("start winword", "Microsoft Word"),
    "excel": ("start excel", "Microsoft Excel"),
    "microsoft excel": ("start excel", "Microsoft Excel"),
    "powerpoint": ("start powerpnt", "Microsoft PowerPoint"),
    "power point": ("start powerpnt", "Microsoft PowerPoint"),
    "ppt": ("start powerpnt", "Microsoft PowerPoint"),
    "outlook": ("start outlook", "Microsoft Outlook"),
    "onenote": ("start onenote", "OneNote"),
    "access": ("start msaccess", "Microsoft Access"),
    
    # Development
    "vscode": ("start code", "Visual Studio Code"),
    "vs code": ("start code", "Visual Studio Code"),
    "visual studio code": ("start code", "Visual Studio Code"),
    "visual studio": ("start devenv", "Visual Studio"),
    "android studio": ("start studio64", "Android Studio"),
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
    "notepad++": ("start notepad++", "Notepad++"),
    "notepad plus": ("start notepad++", "Notepad++"),
    
    # Communication
    "discord": ("start discord:", "Discord"),
    "dis cord": ("start discord:", "Discord"),
    "telegram": ("start telegram:", "Telegram"),
    "slack": ("start slack:", "Slack"),
    "zoom": ("start zoommtg:", "Zoom"),
    "teams": ("start msteams:", "Microsoft Teams"),
    "microsoft teams": ("start msteams:", "Microsoft Teams"),
    "skype": ("start skype:", "Skype"),
    "whatsapp desktop": ("start whatsapp:", "WhatsApp Desktop"),
    "whatsapp app": ("start whatsapp:", "WhatsApp Desktop"),
    "signal": ("start signal:", "Signal"),
    "viber": ("start viber:", "Viber"),
    "messenger": ("start messenger:", "Facebook Messenger"),
    
    # Media
    "vlc": ("start vlc", "VLC Media Player"),
    "spotify app": ("start spotify:", "Spotify"),
    "obs": ("start obs64", "OBS Studio"),
    "obs studio": ("start obs64", "OBS Studio"),
    "audacity": ("start audacity", "Audacity"),
    "groove": ("start mswindowsmusic:", "Groove Music"),
    "movies": ("start mswindowsvideo:", "Movies & TV"),
    
    # Creative
    "photoshop": ("start photoshop", "Adobe Photoshop"),
    "adobe photoshop": ("start photoshop", "Adobe Photoshop"),
    "illustrator": ("start illustrator", "Adobe Illustrator"),
    "premiere": ("start premiere", "Adobe Premiere Pro"),
    "premiere pro": ("start premiere", "Adobe Premiere Pro"),
    "after effects": ("start afterfx", "Adobe After Effects"),
    "gimp": ("start gimp", "GIMP"),
    "blender": ("start blender", "Blender"),
    "davinci resolve": ("start resolve", "DaVinci Resolve"),
    "clipchamp": ("start ms-clipchamp:", "Clipchamp"),
    
    # Gaming
    "steam": ("start steam:", "Steam"),
    "epic games": ("start com.epicgames.launcher:", "Epic Games"),
    "epic": ("start com.epicgames.launcher:", "Epic Games"),
    "origin": ("start origin:", "EA Origin"),
    "ea": ("start origin:", "EA Origin"),
    "ubisoft": ("start uplay:", "Ubisoft Connect"),
    "uplay": ("start uplay:", "Ubisoft Connect"),
    "battle net": ("start battlenet:", "Battle.net"),
    "battlenet": ("start battlenet:", "Battle.net"),
    "minecraft": ("start minecraft:", "Minecraft"),
    "gog": ("start goggalaxy:", "GOG Galaxy"),
    "xbox": ("start xbox:", "Xbox"),
    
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
    "photos app": ("start ms-photos:", "Photos"),
    "camera": ("start microsoft.windows.camera:", "Camera"),
    "weather app": ("start bingweather:", "Weather"),
    "news app": ("start bingnews:", "News"),
    "maps app": ("start bingmaps:", "Maps"),
    
    # Compression
    "winrar": ("start winrar", "WinRAR"),
    "7zip": ("start 7zFM", "7-Zip"),
    "seven zip": ("start 7zFM", "7-Zip"),
}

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
    "brave": "brave.exe",
    "opera": "opera.exe",
    "word": "WINWORD.EXE",
    "microsoft word": "WINWORD.EXE",
    "excel": "EXCEL.EXE",
    "microsoft excel": "EXCEL.EXE",
    "powerpoint": "POWERPNT.EXE",
    "ppt": "POWERPNT.EXE",
    "outlook": "OUTLOOK.EXE",
    "spotify": "Spotify.exe",
    "discord": "Discord.exe",
    "telegram": "Telegram.exe",
    "slack": "slack.exe",
    "teams": "Teams.exe",
    "microsoft teams": "Teams.exe",
    "zoom": "Zoom.exe",
    "skype": "Skype.exe",
    "whatsapp": "WhatsApp.exe",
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
    "obs": "obs64.exe",
    "steam": "steam.exe",
    "photoshop": "Photoshop.exe",
    "premiere": "Adobe Premiere Pro.exe",
    "blender": "blender.exe",
    "notepad++": "notepad++.exe",
}


# =============================================================================
# TTS ENGINE
# =============================================================================

class TTSEngine:
    """Thread-safe text-to-speech engine."""
    
    def __init__(self):
        self._lock = threading.Lock()
    
    def speak(self, text: str, callback: Optional[Callable] = None):
        """Speak text in a separate thread."""
        def _speak():
            with self._lock:
                try:
                    engine = pyttsx3.init()
                    voices = engine.getProperty('voices')
                    
                    # Find female voice
                    for voice in voices:
                        if 'zira' in voice.name.lower() or 'hazel' in voice.name.lower():
                            engine.setProperty('voice', voice.id)
                            break
                    else:
                        if len(voices) > 1:
                            engine.setProperty('voice', voices[1].id)
                    
                    engine.setProperty('rate', 165)
                    engine.setProperty('volume', 0.95)
                    
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
                    del engine
                except Exception as e:
                    print(f"[TTS ERROR]: {e}")
                finally:
                    if callback:
                        callback()
        
        thread = threading.Thread(target=_speak, daemon=True)
        thread.start()


# =============================================================================
# VOICE LISTENER
# =============================================================================

class VoiceListener:
    """Handles speech recognition in a separate thread with optimized settings."""
    
    def __init__(self, mic_index: int = MIC_DEVICE_INDEX):
        self.mic_index = mic_index
        self.recognizer = sr.Recognizer()
        self._stop_event = threading.Event()
        self._is_listening = False
        self._listen_thread = None
        self.on_speech_recognized = None
        self.on_listening_start = None
        self.on_listening_stop = None
        self.on_error = None
        
        # Pre-configure recognizer for faster response
        self._configure_recognizer()
        
    def _configure_recognizer(self):
        """Configure recognizer settings for optimal speed and accuracy."""
        # Energy threshold - higher value = less sensitive to background noise
        # Range: 50-4000, default ~300, we use 400 for better noise rejection
        self.recognizer.energy_threshold = 400
        
        # Disable dynamic threshold for consistent behavior
        self.recognizer.dynamic_energy_threshold = False
        
        # Pause threshold - seconds of silence before phrase is considered complete
        # Lower = faster response, but may cut off longer pauses in speech
        self.recognizer.pause_threshold = 0.4
        
        # Non-speaking duration - minimum seconds of silence to mark end of phrase
        self.recognizer.non_speaking_duration = 0.3
        
        # Operation timeout - max seconds to wait for phrase to start
        self.recognizer.operation_timeout = None
        
    def calibrate(self):
        """Calibrate for ambient noise - run once at startup."""
        try:
            with sr.Microphone(device_index=self.mic_index) as source:
                # Quick calibration - 0.5s is sufficient for most environments
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Ensure threshold is high enough after calibration
                self.recognizer.energy_threshold = max(400, self.recognizer.energy_threshold)
                
                # Keep dynamic threshold off for consistency
                self.recognizer.dynamic_energy_threshold = False
                return True
        except Exception as e:
            if self.on_error:
                self.on_error(f"Microphone error: {e}")
            return False
    
    def start_listening(self, phrase_limit: int = 8):
        """Start continuous listening with optimized settings."""
        if self._is_listening:
            return
        
        self._stop_event.clear()
        self._is_listening = True
        
        def _listen_loop():
            try:
                with sr.Microphone(device_index=self.mic_index) as source:
                    while not self._stop_event.is_set():
                        if self.on_listening_start:
                            self.on_listening_start()
                        
                        try:
                            # Listen with phrase time limit for faster response
                            audio = self.recognizer.listen(
                                source, 
                                timeout=None,  # Don't timeout waiting for speech
                                phrase_time_limit=phrase_limit  # Max 8 seconds per phrase
                            )
                            
                            # Use Google with show_all=False for faster response
                            text = self.recognizer.recognize_google(audio).lower()
                            
                            if self.on_speech_recognized and text:
                                self.on_speech_recognized(text)
                                
                        except sr.UnknownValueError:
                            pass  # No speech detected - continue listening
                        except sr.RequestError as e:
                            if self.on_error:
                                self.on_error(f"Network error: {e}")
                        except Exception as e:
                            if self.on_error and not self._stop_event.is_set():
                                self.on_error(f"Listen error: {e}")
                                
            except Exception as e:
                if self.on_error:
                    self.on_error(f"Microphone error: {e}")
            finally:
                self._is_listening = False
                if self.on_listening_stop:
                    self.on_listening_stop()
        
        self._listen_thread = threading.Thread(target=_listen_loop, daemon=True)
        self._listen_thread.start()
    
    def stop_listening(self):
        """Stop listening."""
        self._stop_event.set()
        self._is_listening = False
    
    @property
    def is_listening(self):
        return self._is_listening


# =============================================================================
# ANIMATED MICROPHONE WIDGET
# =============================================================================

class AnimatedMicButton(ctk.CTkCanvas):
    """A beautiful animated microphone button."""
    
    def __init__(self, master, size=120, command=None, **kwargs):
        super().__init__(master, width=size, height=size, 
                        bg=COLORS["bg_dark"], highlightthickness=0, **kwargs)
        
        self.size = size
        self.center = size // 2
        self.command = command
        
        # Animation state
        self._state = "idle"  # idle, listening, processing, speaking
        self._pulse_phase = 0
        self._ring_phases = [0, 0.33, 0.66]
        self._animation_id = None
        
        # Draw initial state
        self._draw()
        
        # Bind click
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_hover_enter)
        self.bind("<Leave>", self._on_hover_leave)
        
    def _on_click(self, event):
        if self.command:
            self.command()
    
    def _on_hover_enter(self, event):
        self.configure(cursor="hand2")
    
    def _on_hover_leave(self, event):
        self.configure(cursor="")
    
    def set_state(self, state: str):
        """Set the button state: idle, listening, processing, speaking"""
        self._state = state
        if state in ["listening", "processing", "speaking"]:
            self._start_animation()
        else:
            self._stop_animation()
            self._draw()
    
    def _start_animation(self):
        if self._animation_id is None:
            self._animate()
    
    def _stop_animation(self):
        if self._animation_id:
            self.after_cancel(self._animation_id)
            self._animation_id = None
    
    def _animate(self):
        self._pulse_phase = (self._pulse_phase + 0.08) % 1.0
        for i in range(len(self._ring_phases)):
            self._ring_phases[i] = (self._ring_phases[i] + 0.03) % 1.0
        self._draw()
        self._animation_id = self.after(33, self._animate)  # ~30 FPS
    
    def _draw(self):
        self.delete("all")
        
        # Background circle with gradient effect
        if self._state == "idle":
            self._draw_idle()
        elif self._state == "listening":
            self._draw_listening()
        elif self._state == "processing":
            self._draw_processing()
        elif self._state == "speaking":
            self._draw_speaking()
    
    def _draw_idle(self):
        # Outer ring
        self.create_oval(10, 10, self.size-10, self.size-10, 
                        outline=COLORS["border"], width=2)
        # Inner circle
        self.create_oval(25, 25, self.size-25, self.size-25,
                        fill=COLORS["bg_elevated"], outline=COLORS["border"], width=1)
        # Microphone icon (simplified)
        self._draw_mic_icon(COLORS["text_secondary"])
    
    def _draw_listening(self):
        import math
        
        # Animated rings
        for i, phase in enumerate(self._ring_phases):
            alpha = 1.0 - phase
            radius = 20 + phase * 40
            offset = self.center - radius
            
            # Pulse effect
            color = self._blend_color(COLORS["accent_blue"], COLORS["bg_dark"], 1 - alpha)
            
            self.create_oval(offset, offset, 
                           self.center + radius, self.center + radius,
                           outline=color, width=2)
        
        # Center circle with glow
        glow_size = 3 + math.sin(self._pulse_phase * 2 * math.pi) * 2
        self.create_oval(25 - glow_size, 25 - glow_size, 
                        self.size - 25 + glow_size, self.size - 25 + glow_size,
                        fill=COLORS["glow_blue"], outline="")
        self.create_oval(25, 25, self.size-25, self.size-25,
                        fill=COLORS["accent_blue"], outline="")
        
        # Microphone icon
        self._draw_mic_icon(COLORS["text_primary"])
    
    def _draw_processing(self):
        import math
        
        # Spinning dots
        for i in range(8):
            angle = (i / 8) * 2 * math.pi + self._pulse_phase * 2 * math.pi
            x = self.center + math.cos(angle) * 40
            y = self.center + math.sin(angle) * 40
            size = 4 + (math.sin((self._pulse_phase + i/8) * 2 * math.pi) + 1) * 2
            alpha = 0.3 + (math.sin((self._pulse_phase + i/8) * 2 * math.pi) + 1) * 0.35
            color = self._blend_color(COLORS["accent_purple"], COLORS["bg_dark"], alpha)
            self.create_oval(x - size, y - size, x + size, y + size, fill=color, outline="")
        
        # Center circle
        self.create_oval(30, 30, self.size-30, self.size-30,
                        fill=COLORS["accent_purple"], outline="")
        
        # Processing icon (three dots)
        for i in range(3):
            offset = (i - 1) * 12
            y_offset = math.sin((self._pulse_phase + i * 0.2) * 2 * math.pi) * 4
            self.create_oval(self.center + offset - 4, self.center + y_offset - 4,
                           self.center + offset + 4, self.center + y_offset + 4,
                           fill=COLORS["text_primary"], outline="")
    
    def _draw_speaking(self):
        import math
        
        # Sound wave effect
        for i in range(4):
            phase_offset = i * 0.25
            amplitude = 5 + math.sin((self._pulse_phase + phase_offset) * 2 * math.pi) * 10
            radius = 35 + i * 12
            
            # Draw arc segments
            self.create_arc(self.center - radius, self.center - radius,
                          self.center + radius, self.center + radius,
                          start=60 + amplitude, extent=60 - amplitude * 2,
                          outline=COLORS["accent_green"], width=2, style="arc")
            self.create_arc(self.center - radius, self.center - radius,
                          self.center + radius, self.center + radius,
                          start=240 + amplitude, extent=60 - amplitude * 2,
                          outline=COLORS["accent_green"], width=2, style="arc")
        
        # Center circle
        self.create_oval(30, 30, self.size-30, self.size-30,
                        fill=COLORS["accent_green"], outline="")
        
        # Speaker icon
        self._draw_speaker_icon(COLORS["text_primary"])
    
    def _draw_mic_icon(self, color):
        """Draw a microphone icon in the center."""
        cx, cy = self.center, self.center
        
        # Mic body
        self.create_rectangle(cx-8, cy-20, cx+8, cy+5, fill=color, outline="")
        self.create_oval(cx-8, cy-25, cx+8, cy-15, fill=color, outline="")
        self.create_oval(cx-8, cy, cx+8, cy+10, fill=color, outline="")
        
        # Stand arc
        self.create_arc(cx-15, cy-10, cx+15, cy+20, start=180, extent=180,
                       outline=color, width=3, style="arc")
        
        # Stand line
        self.create_line(cx, cy+20, cx, cy+28, fill=color, width=3)
        self.create_line(cx-10, cy+28, cx+10, cy+28, fill=color, width=3)
    
    def _draw_speaker_icon(self, color):
        """Draw a speaker icon in the center."""
        cx, cy = self.center, self.center
        
        # Speaker body
        self.create_polygon(cx-12, cy-8, cx-12, cy+8, cx-4, cy+8, cx+8, cy+16, 
                          cx+8, cy-16, cx-4, cy-8, fill=color, outline="")
    
    def _blend_color(self, color1: str, color2: str, ratio: float) -> str:
        """Blend two hex colors."""
        def hex_to_rgb(hex_color):
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        def rgb_to_hex(rgb):
            return '#{:02x}{:02x}{:02x}'.format(*[max(0, min(255, int(c))) for c in rgb])
        
        r1, g1, b1 = hex_to_rgb(color1)
        r2, g2, b2 = hex_to_rgb(color2)
        
        r = r1 * ratio + r2 * (1 - ratio)
        g = g1 * ratio + g2 * (1 - ratio)
        b = b1 * ratio + b2 * (1 - ratio)
        
        return rgb_to_hex((r, g, b))


# =============================================================================
# COMMAND PROCESSOR
# =============================================================================

class CommandProcessor:
    """Process voice commands and return responses."""
    
    def __init__(self, tts: TTSEngine, on_speak_start=None, on_speak_done=None):
        self.tts = tts
        self.on_speak_start = on_speak_start
        self.on_speak_done = on_speak_done
    
    def speak(self, text: str):
        """Speak with callbacks."""
        if self.on_speak_start:
            self.on_speak_start()
        self.tts.speak(text, callback=self.on_speak_done)
        return text
    
    def process(self, command: str) -> tuple[str, str]:
        """
        Process a command and return (action_type, response_text).
        action_type: "exit", "admin", "normal", "unknown"
        """
        if not command:
            return ("unknown", "")
        
        # Run through NLU pipeline
        result = process_nlu(command, WAKE_WORD_VARIATIONS)
        intent = result.intent
        
        # Route based on intent
        if intent == Intent.EXIT_ASSISTANT:
            response = self.speak("Goodbye! Shutting down.")
            return ("exit", response)
        
        if intent == Intent.ADMIN_COMMAND:
            response = self.speak("This action requires admin access.")
            return ("admin", response)
        
        if intent == Intent.ASSISTANT_IDENTITY:
            response = random.choice([
                "Hey! I'm Titan, your personal voice assistant. I'm here to help you get things done on your PC.",
                "I'm Titan! Think of me as your helpful computer companion.",
                "I'm Titan, your voice assistant. I'm here to make your life a bit easier!"
            ])
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.HELP_REQUEST:
            response = "I can help with lots of things! Opening websites and apps, controlling volume and music, taking screenshots, searching the web, and much more. Just tell me what you need!"
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.OPEN_WEBSITE:
            target = result.target or ""
            target_lower = target.lower().strip()
            responses = [
                f"Opening {target_lower.title()} for you.",
                f"Sure thing! Here's {target_lower.title()}.",
                f"Got it! Pulling up {target_lower.title()} now.",
            ]
            response = random.choice(responses)
            self.speak(response)
            
            if target_lower in WEBSITE_URLS:
                webbrowser.open(WEBSITE_URLS[target_lower])
            elif "." in target:
                webbrowser.open(f"https://{target}")
            else:
                webbrowser.open(f"https://{target}.com")
            return ("normal", response)
        
        if intent == Intent.OPEN_APPLICATION:
            target = result.target or ""
            target_lower = target.lower().strip()
            
            # Check if this app should bypass to web
            if target_lower in WEB_BYPASS_APPS and target_lower in WEBSITE_URLS:
                responses = [
                    f"Opening {target_lower.title()} in your browser.",
                    f"Here's {target_lower.title()} on the web.",
                ]
                response = random.choice(responses)
                self.speak(response)
                webbrowser.open(WEBSITE_URLS[target_lower])
                return ("normal", response)
            
            responses = [
                f"Opening {target_lower.title()} for you.",
                f"Sure! Here's {target_lower.title()}.",
                f"Got it! Launching {target_lower.title()} now.",
            ]
            response = random.choice(responses)
            self.speak(response)
            
            if target_lower in APP_COMMANDS:
                cmd, name = APP_COMMANDS[target_lower]
                if isinstance(cmd, list):
                    subprocess.Popen(cmd)
                else:
                    os.system(cmd)
            elif target_lower in APP_START_COMMANDS:
                cmd, name = APP_START_COMMANDS[target_lower]
                os.system(cmd)
            else:
                # Unknown app - search in Start Menu
                os.system(f'powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'{{LWIN}}\'); Start-Sleep -Milliseconds 500; $wsh.SendKeys(\'{target}\'); Start-Sleep -Milliseconds 300; $wsh.SendKeys(\'{{ENTER}}\')"')
            
            return ("normal", response)
        
        if intent == Intent.CLOSE_APPLICATION:
            target = result.target or ""
            target_lower = target.lower().strip()
            response = f"Closing {target_lower}."
            self.speak(response)
            
            if target_lower in APP_PROCESS_NAMES:
                process_name = APP_PROCESS_NAMES[target_lower]
                os.system(f"taskkill /f /im {process_name} >nul 2>&1")
            else:
                os.system(f"taskkill /f /im {target}.exe >nul 2>&1")
            
            return ("normal", response)
        
        if intent == Intent.SEARCH_GOOGLE:
            query = result.query or result.normalized
            responses = [
                f"Let me search for {query}.",
                f"Searching for {query} now.",
                f"Looking up {query} for you."
            ]
            response = random.choice(responses)
            self.speak(response)
            webbrowser.open(f"https://google.com/search?q={query}")
            return ("normal", response)
        
        if intent == Intent.SEARCH_YOUTUBE:
            query = result.query or result.normalized
            responses = [
                f"Searching YouTube for {query}.",
                f"Looking for {query} on YouTube.",
            ]
            response = random.choice(responses)
            self.speak(response)
            webbrowser.open(f"https://youtube.com/results?search_query={query}")
            return ("normal", response)
        
        if intent == Intent.CONTROL_VOLUME_UP:
            response = random.choice(["Turning it up.", "Volume up.", "A bit louder."])
            self.speak(response)
            os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]175)"')
            return ("normal", response)
        
        if intent == Intent.CONTROL_VOLUME_DOWN:
            response = random.choice(["Turning it down.", "Volume down.", "A bit quieter."])
            self.speak(response)
            os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]174)"')
            return ("normal", response)
        
        if intent == Intent.CONTROL_VOLUME_MUTE:
            response = "Muted."
            self.speak(response)
            os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"')
            return ("normal", response)
        
        if intent == Intent.CONTROL_VOLUME_SET:
            level = extract_number(command)
            command_lower = command.lower()
            
            # Detect max/min from command text for better responses
            if any(w in command_lower for w in ["max", "maximum", "full", "highest"]):
                level = 100
            elif any(w in command_lower for w in ["min", "minimum", "lowest", "zero"]):
                level = 0
            
            if level is not None:
                if PYCAW_AVAILABLE:
                    try:
                        devices = AudioUtilities.GetSpeakers()
                        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                        volume = interface.QueryInterface(IAudioEndpointVolume)
                        volume.SetMasterVolumeLevelScalar(level / 100.0, None)
                        if level == 100:
                            response = random.choice(["Volume maxed out!", "Full volume!", "Maximum volume set."])
                        elif level == 0:
                            response = random.choice(["Volume set to minimum.", "Volume at zero.", "Lowest volume set."])
                        else:
                            response = f"Volume set to {level} percent."
                    except Exception:
                        response = f"Setting volume to {level} percent."
                        for _ in range(10):
                            os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]174)"')
                        steps = level // 2
                        for _ in range(steps):
                            os.system('powershell -Command "(New-Object -ComObject WScript.Shell).SendKeys([char]175)"')
                else:
                    response = f"Setting volume to {level} percent."
            else:
                response = "I couldn't understand the volume level."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.CONTROL_BRIGHTNESS_UP:
            response = random.choice(["Brightness up.", "Making it brighter.", "Increasing brightness."])
            self.speak(response)
            if SBC_AVAILABLE:
                try:
                    current = sbc.get_brightness()[0]
                    sbc.set_brightness(min(100, current + 20))
                except Exception:
                    os.system('powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,100)"')
            return ("normal", response)
        
        if intent == Intent.CONTROL_BRIGHTNESS_DOWN:
            response = random.choice(["Brightness down.", "Dimming the screen.", "Decreasing brightness."])
            self.speak(response)
            if SBC_AVAILABLE:
                try:
                    current = sbc.get_brightness()[0]
                    sbc.set_brightness(max(0, current - 20))
                except Exception:
                    os.system('powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,30)"')
            return ("normal", response)
        
        if intent == Intent.CONTROL_BRIGHTNESS_SET:
            level = extract_number(command)
            command_lower = command.lower()
            
            # Detect max/min from command text for better responses
            if any(w in command_lower for w in ["max", "maximum", "full", "highest"]):
                level = 100
            elif any(w in command_lower for w in ["min", "minimum", "lowest", "zero"]):
                level = 0
            
            if level is not None:
                if SBC_AVAILABLE:
                    try:
                        sbc.set_brightness(level)
                        if level == 100:
                            response = random.choice(["Brightness maxed out!", "Full brightness!", "Maximum brightness set."])
                        elif level == 0:
                            response = random.choice(["Brightness set to minimum.", "Screen at lowest brightness.", "Minimum brightness set."])
                        else:
                            response = f"Brightness set to {level} percent."
                    except Exception:
                        response = f"I'll try to set brightness to {level} percent."
                        os.system(f'powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})"')
                else:
                    response = f"Setting brightness to {level} percent."
                    os.system(f'powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})"')
            else:
                response = "I couldn't understand the brightness level."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.TOGGLE_WIFI:
            text_lower = command.lower()
            if any(w in text_lower for w in ["on", "enable", "connect", "activate"]):
                response = "Turning on WiFi."
                self.speak(response)
                os.system('powershell -Command "Set-NetAdapterSoftware -Name Wi-Fi -Enabled $True" 2>nul || netsh interface set interface "Wi-Fi" enable')
            else:
                response = "Turning off WiFi."
                self.speak(response)
                os.system('netsh interface set interface "Wi-Fi" disable')
            return ("normal", response)
        
        if intent == Intent.TOGGLE_BLUETOOTH:
            text_lower = command.lower()
            if any(w in text_lower for w in ["on", "enable", "connect", "activate"]):
                response = "Turning on Bluetooth. Please check your system settings."
                self.speak(response)
                os.system('start ms-settings:bluetooth')
            else:
                response = "Turning off Bluetooth. Please check your system settings."
                self.speak(response)
                os.system('start ms-settings:bluetooth')
            return ("normal", response)
        
        if intent == Intent.GET_BATTERY:
            if PSUTIL_AVAILABLE:
                try:
                    battery = psutil.sensors_battery()
                    if battery:
                        percent = battery.percent
                        plugged = "and charging" if battery.power_plugged else "on battery power"
                        response = f"Your battery is at {percent} percent, {plugged}."
                    else:
                        response = "I couldn't find a battery. This might be a desktop computer."
                except Exception:
                    response = "I couldn't get the battery status."
            else:
                response = "Battery monitoring isn't available. Please install psutil."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.SEARCH_START_MENU:
            # Fallback for unknown apps - search in Start Menu
            target = result.target or result.query or ""
            if target:
                response = f"Searching for {target} in Start Menu."
                self.speak(response)
                # Press Windows key, type app name, press Enter
                os.system(f'powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'{{LWIN}}\'); Start-Sleep -Milliseconds 500; $wsh.SendKeys(\'{target}\'); Start-Sleep -Milliseconds 300; $wsh.SendKeys(\'{{ENTER}}\')"')
                return ("normal", response)
        
        if intent == Intent.GET_TIME:
            current_time = datetime.datetime.now().strftime("%I:%M %p")
            response = random.choice([
                f"It's {current_time}.",
                f"The time is {current_time}.",
                f"Right now it's {current_time}."
            ])
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.GET_DATE:
            current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
            response = random.choice([
                f"Today is {current_date}.",
                f"It's {current_date}."
            ])
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.MEDIA_PLAY:
            response = random.choice(["Playing!", "Resuming playback.", "Music on!"])
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]179)"')
            return ("normal", response)
        
        if intent == Intent.MEDIA_PAUSE:
            response = random.choice(["Paused.", "Music paused.", "Got it, pausing."])
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]179)"')
            return ("normal", response)
        
        if intent == Intent.MEDIA_NEXT:
            response = random.choice(["Skipping to next.", "Next track!", "On to the next one."])
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]176)"')
            return ("normal", response)
        
        if intent == Intent.MEDIA_PREVIOUS:
            response = random.choice(["Going back.", "Previous track.", "Back to the last one."])
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]177)"')
            return ("normal", response)
        
        if intent == Intent.SCREEN_CONTROL:
            action = result.extra or ""
            actions = {
                "lock": ("rundll32.exe user32.dll,LockWorkStation", "Locking your screen now."),
                "screenshot": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^#{s}\')"', "Taking a screenshot for you."),
                "show_desktop": ('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#d\')"', "Done! All windows minimized."),
            }
            if action in actions:
                cmd, response = actions[action]
                self.speak(response)
                os.system(cmd)
                return ("normal", response)
        
        # --- SYSTEM INFO ---
        if intent == Intent.GET_IP_ADDRESS:
            try:
                import socket
                hostname = socket.gethostname()
                local_ip = socket.gethostbyname(hostname)
                response = f"Your local IP address is {local_ip}."
            except Exception:
                response = "I couldn't get your IP address."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.GET_RAM_USAGE:
            if PSUTIL_AVAILABLE:
                mem = psutil.virtual_memory()
                response = f"RAM usage is {mem.percent}%. {mem.used // (1024**3)} GB used out of {mem.total // (1024**3)} GB total."
            else:
                response = "Psutil is not available. Please install it."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.GET_CPU_USAGE:
            if PSUTIL_AVAILABLE:
                cpu_percent = psutil.cpu_percent(interval=1)
                response = f"CPU usage is {cpu_percent}%."
            else:
                response = "Psutil is not available."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.GET_DISK_SPACE:
            if PSUTIL_AVAILABLE:
                disk = psutil.disk_usage('C:')
                free_gb = disk.free // (1024**3)
                total_gb = disk.total // (1024**3)
                response = f"C drive has {free_gb} GB free out of {total_gb} GB total. {disk.percent}% used."
            else:
                response = "Psutil is not available."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.GET_SYSTEM_INFO:
            if PSUTIL_AVAILABLE:
                import platform
                cpu_count = psutil.cpu_count()
                mem_total = psutil.virtual_memory().total // (1024**3)
                response = f"You have {cpu_count} CPU cores, {mem_total} GB RAM, running {platform.system()} {platform.release()}."
            else:
                import platform
                response = f"Running {platform.system()} {platform.release()}."
            self.speak(response)
            return ("normal", response)
        
        # --- FILE OPERATIONS ---
        if intent == Intent.EMPTY_RECYCLE_BIN:
            response = "Emptying recycle bin..."
            self.speak(response)
            os.system('powershell -Command "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"')
            return ("normal", response)
        
        if intent == Intent.OPEN_RECENT_FILES:
            response = "Opening recent files."
            self.speak(response)
            os.system('explorer shell:recent')
            return ("normal", response)
        
        # --- CLIPBOARD ---
        if intent == Intent.CLIPBOARD_COPY:
            response = "Copying."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^c\')"')
            return ("normal", response)
        
        if intent == Intent.CLIPBOARD_PASTE:
            response = "Pasting."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^v\')"')
            return ("normal", response)
        
        if intent == Intent.CLIPBOARD_READ:
            try:
                import subprocess
                result = subprocess.run(['powershell', '-Command', 'Get-Clipboard'], capture_output=True, text=True)
                clipboard = result.stdout.strip()
                if clipboard:
                    response = f"Clipboard contains: {clipboard[:100]}"
                else:
                    response = "Clipboard is empty."
            except Exception:
                response = "I couldn't read the clipboard."
            self.speak(response)
            return ("normal", response)
        
        if intent == Intent.CLIPBOARD_CLEAR:
            response = "Clipboard cleared."
            self.speak(response)
            os.system('powershell -Command "Set-Clipboard -Value $null"')
            return ("normal", response)
        
        # --- WINDOW MANAGEMENT ---
        if intent == Intent.WINDOW_MINIMIZE_ALL:
            response = "Minimizing all windows."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#m\')"')
            return ("normal", response)
        
        if intent == Intent.WINDOW_SWITCH:
            response = "Switching window."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'%{TAB}\')"')
            return ("normal", response)
        
        if intent == Intent.WINDOW_CLOSE:
            response = "Closing window."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'%{F4}\')"')
            return ("normal", response)
        
        if intent == Intent.WINDOW_SNAP_LEFT:
            response = "Snapping window to left."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#{LEFT}\')"')
            return ("normal", response)
        
        if intent == Intent.WINDOW_SNAP_RIGHT:
            response = "Snapping window to right."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#{RIGHT}\')"')
            return ("normal", response)
        
        if intent == Intent.WINDOW_FULLSCREEN:
            response = "Toggling fullscreen."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'{F11}\')"')
            return ("normal", response)
        
        if intent == Intent.WINDOW_MAXIMIZE:
            response = "Maximizing window."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'#{UP}\')"')
            return ("normal", response)
        
        # --- TIMER (Simple implementation using scheduled task) ---
        if intent == Intent.SET_TIMER:
            minutes = extract_number(command)
            if minutes:
                response = f"Setting timer for {minutes} minutes."
                self.speak(response)
                # Use a simple approach - open alarm app
                os.system('start ms-clock:')
                return ("normal", response)
            else:
                response = "How many minutes should I set the timer for?"
                self.speak(response)
                return ("normal", response)
        
        # --- TEXT OPERATIONS ---
        if intent == Intent.TYPE_TEXT:
            # Extract text after "type "
            text_to_type = command.lower().replace("type ", "", 1).strip()
            if text_to_type:
                response = f"Typing."
                self.speak(response)
                os.system(f'powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'{text_to_type}\')"')
            else:
                response = "What should I type?"
                self.speak(response)
            return ("normal", response)
        
        if intent == Intent.TEXT_UNDO:
            response = "Undoing."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^z\')"')
            return ("normal", response)
        
        if intent == Intent.TEXT_REDO:
            response = "Redoing."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^y\')"')
            return ("normal", response)
        
        if intent == Intent.TEXT_SELECT_ALL:
            response = "Selecting all."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^a\')"')
            return ("normal", response)
        
        if intent == Intent.TEXT_SAVE:
            response = "Saving."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^s\')"')
            return ("normal", response)
        
        # --- POWER MANAGEMENT ---
        if intent == Intent.POWER_SHUTDOWN:
            minutes = extract_number(command) or 0
            if minutes > 0:
                response = f"Shutting down in {minutes} minutes."
                self.speak(response)
                os.system(f'shutdown /s /t {minutes * 60}')
            else:
                response = "Shutting down now. Say cancel shutdown within 30 seconds to abort."
                self.speak(response)
                os.system('shutdown /s /t 30')
            return ("normal", response)
        
        if intent == Intent.POWER_RESTART:
            response = "Restarting your computer."
            self.speak(response)
            os.system('shutdown /r /t 5')
            return ("normal", response)
        
        if intent == Intent.POWER_SLEEP:
            response = "Going to sleep."
            self.speak(response)
            os.system('rundll32.exe powrprof.dll,SetSuspendState 0,1,0')
            return ("normal", response)
        
        if intent == Intent.POWER_HIBERNATE:
            response = "Hibernating."
            self.speak(response)
            os.system('shutdown /h')
            return ("normal", response)
        
        if intent == Intent.POWER_CANCEL_SHUTDOWN:
            response = "Shutdown cancelled."
            self.speak(response)
            os.system('shutdown /a')
            return ("normal", response)
        
        # --- CALCULATIONS ---
        if intent == Intent.CALCULATE:
            try:
                import re
                # Extract mathematical expression
                expr = command.lower()
                # Replace words with operators
                expr = expr.replace("plus", "+").replace("minus", "-").replace("times", "*").replace("x", "*")
                expr = expr.replace("divided by", "/").replace("divided", "/")
                expr = expr.replace("multiply", "*").replace("add", "+").replace("subtract", "-")
                # Remove non-math chars
                expr = re.sub(r'[^0-9+\-*/.() ]', '', expr)
                expr = expr.strip()
                if expr:
                    result_val = eval(expr)
                    response = f"The answer is {result_val}."
                else:
                    response = "I couldn't understand the calculation."
            except Exception:
                response = "I couldn't calculate that."
            self.speak(response)
            return ("normal", response)
        
        # --- HOTKEYS ---
        if intent == Intent.HOTKEY_NEW_TAB:
            response = "Opening new tab."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^t\')"')
            return ("normal", response)
        
        if intent == Intent.HOTKEY_CLOSE_TAB:
            response = "Closing tab."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^w\')"')
            return ("normal", response)
        
        if intent == Intent.HOTKEY_REFRESH:
            response = "Refreshing."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'{F5}\')"')
            return ("normal", response)
        
        if intent == Intent.HOTKEY_ZOOM_IN:
            response = "Zooming in."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^{+}\')"')
            return ("normal", response)
        
        if intent == Intent.HOTKEY_ZOOM_OUT:
            response = "Zooming out."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^{-}\')"')
            return ("normal", response)
        
        if intent == Intent.HOTKEY_PRINT:
            response = "Opening print dialog."
            self.speak(response)
            os.system('powershell -Command "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys(\'^p\')"')
            return ("normal", response)
        
        if intent == Intent.CONVERSATIONAL:
            text_lower = result.normalized.lower()
            
            if "how are you" in text_lower:
                response = "I'm doing well, thank you for asking. How can I assist you?"
            elif "joke" in text_lower:
                jokes = [
                    "Why do programmers prefer dark mode? Because light attracts bugs.",
                    "Why was the computer cold? It left its Windows open.",
                    "There are only 10 types of people: those who understand binary, and those who don't.",
                ]
                response = random.choice(jokes)
            elif "fact" in text_lower or "interesting" in text_lower:
                facts = [
                    "Did you know? Honey never spoils. 3000-year-old honey from Egyptian tombs was still edible.",
                    "Octopuses have three hearts and blue blood.",
                    "The first computer programmer was Ada Lovelace, in the 1840s.",
                ]
                response = random.choice(facts)
            elif "thank" in text_lower:
                response = random.choice(["You're welcome!", "Happy to help!", "Anytime!"])
            else:
                response = "I'm here to help. Try asking me to open an app or search for something."
            
            self.speak(response)
            return ("normal", response)
        
        # Fallback - offer to search
        if result.fallback_action == "search":
            query = result.query or result.normalized
            response = f"I'll look that up for you."
            self.speak(response)
            webbrowser.open(f"https://google.com/search?q={query}")
            return ("normal", response)
        
        # Unknown command
        response = "I'm not quite sure what you need. Try saying 'help' to see what I can do."
        self.speak(response)
        return ("unknown", response)


# =============================================================================
# MAIN APPLICATION WINDOW
# =============================================================================

class TitanApp(ctk.CTk):
    """Main Titan Voice Assistant Application."""
    
    def __init__(self):
        super().__init__()
        
        # Window configuration
        self.title("Titan")
        self.geometry("380x520")
        self.minsize(320, 400)
        self.configure(fg_color=COLORS["bg_dark"])
        
        # Make window float on top
        self.attributes("-topmost", True)
        
        # Remove default title bar for custom look (optional)
        # self.overrideredirect(True)
        
        # State
        self._is_compact = False
        self._is_always_listen = True
        self._in_conversation = False
        self._last_command_time = 0
        self._command_history = []
        
        # Components
        self.tts = TTSEngine()
        self.listener = VoiceListener()
        self.processor = CommandProcessor(
            self.tts,
            on_speak_start=self._on_speak_start,
            on_speak_done=self._on_speak_done
        )
        
        # Setup callbacks
        self.listener.on_speech_recognized = self._on_speech
        self.listener.on_listening_start = self._on_listening_start
        self.listener.on_listening_stop = self._on_listening_stop
        self.listener.on_error = self._on_error
        
        # Build UI
        self._build_ui()
        
        # System tray
        self._setup_tray()
        
        # Start
        self.after(100, self._initialize)
    
    def _build_ui(self):
        """Build the user interface."""
        # Main container with padding
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=15)
        
        # Header
        self.header = ctk.CTkFrame(self.main_frame, fg_color="transparent", height=40)
        self.header.pack(fill="x", pady=(0, 10))
        
        # Title
        self.title_label = ctk.CTkLabel(
            self.header, 
            text="✦ TITAN",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=COLORS["accent_blue"]
        )
        self.title_label.pack(side="left")
        
        # Compact mode button
        self.compact_btn = ctk.CTkButton(
            self.header,
            text="◫",
            width=30,
            height=30,
            fg_color="transparent",
            hover_color=COLORS["bg_elevated"],
            text_color=COLORS["text_secondary"],
            command=self._toggle_compact
        )
        self.compact_btn.pack(side="right", padx=5)
        
        # Always on top toggle
        self.pin_btn = ctk.CTkButton(
            self.header,
            text="📌",
            width=30,
            height=30,
            fg_color=COLORS["bg_elevated"],
            hover_color=COLORS["bg_card"],
            text_color=COLORS["accent_blue"],
            command=self._toggle_always_on_top
        )
        self.pin_btn.pack(side="right")
        
        # Microphone button container
        self.mic_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.mic_container.pack(pady=20)
        
        self.mic_button = AnimatedMicButton(
            self.mic_container, 
            size=140,
            command=self._toggle_listen_mode
        )
        self.mic_button.pack()
        
        # Status label
        self.status_label = ctk.CTkLabel(
            self.main_frame,
            text="Initializing...",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_secondary"]
        )
        self.status_label.pack(pady=(5, 15))
        
        # Response display
        self.response_frame = ctk.CTkFrame(
            self.main_frame,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"]
        )
        self.response_frame.pack(fill="x", pady=10)
        
        self.response_label = ctk.CTkLabel(
            self.response_frame,
            text="Say \"Hey Titan\" to start...",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text_primary"],
            wraplength=300,
            justify="center"
        )
        self.response_label.pack(padx=15, pady=20)
        
        # Command history
        self.history_frame = ctk.CTkFrame(
            self.main_frame,
            fg_color="transparent"
        )
        self.history_frame.pack(fill="x", pady=(10, 5))
        
        self.history_label = ctk.CTkLabel(
            self.history_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
            anchor="w"
        )
        self.history_label.pack(fill="x")
        
        # Mode toggle buttons
        self.mode_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.mode_frame.pack(fill="x", pady=10)
        
        self.always_listen_btn = ctk.CTkButton(
            self.mode_frame,
            text="🎤 Always Listen",
            font=ctk.CTkFont(size=12),
            fg_color=COLORS["accent_blue"],
            hover_color=COLORS["glow_blue"],
            height=36,
            corner_radius=8,
            command=lambda: self._set_mode("always")
        )
        self.always_listen_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))
        
        self.push_talk_btn = ctk.CTkButton(
            self.mode_frame,
            text="👆 Push to Talk",
            font=ctk.CTkFont(size=12),
            fg_color=COLORS["bg_elevated"],
            hover_color=COLORS["bg_card"],
            text_color=COLORS["text_secondary"],
            height=36,
            corner_radius=8,
            command=lambda: self._set_mode("push")
        )
        self.push_talk_btn.pack(side="right", expand=True, fill="x", padx=(5, 0))
        
        # Footer status
        self.footer = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.footer.pack(fill="x", pady=(10, 0))
        
        self.footer_status = ctk.CTkLabel(
            self.footer,
            text="● Ready",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["accent_green"]
        )
        self.footer_status.pack(side="left")
    
    def _initialize(self):
        """Initialize the voice listener."""
        self._update_status("Calibrating microphone...")
        
        def calibrate():
            success = self.listener.calibrate()
            if success:
                self.after(0, self._start_listening)
            else:
                self.after(0, lambda: self._update_status("Microphone error!"))
        
        threading.Thread(target=calibrate, daemon=True).start()
    
    def _start_listening(self):
        """Start listening for voice commands."""
        if self._is_always_listen:
            self.listener.start_listening(phrase_limit=3)
            self._update_status("Listening for \"Hey Titan\"...")
            self.mic_button.set_state("listening")
    
    def _update_status(self, text: str):
        """Update the status label."""
        self.status_label.configure(text=text)
    
    def _update_response(self, text: str):
        """Update the response display."""
        self.response_label.configure(text=text)
    
    def _add_to_history(self, command: str, success: bool = True):
        """Add a command to history."""
        icon = "✓" if success else "✗"
        self._command_history.insert(0, f"{icon} \"{command}\"")
        self._command_history = self._command_history[:3]
        
        history_text = "  |  ".join(self._command_history)
        self.history_label.configure(text=history_text)
    
    def _on_speech(self, text: str):
        """Handle recognized speech."""
        print(f"[Heard]: {text}")
        
        # Check for wake word if not in conversation
        if not self._in_conversation:
            wake_detected = any(var in text for var in WAKE_WORD_VARIATIONS)
            
            if not wake_detected:
                # Try fuzzy matching
                from nlu_pipeline import fuzzy_match
                words = text.split()
                for word in words:
                    if fuzzy_match(word, "titan", threshold=0.6):
                        wake_detected = True
                        break
            
            if wake_detected:
                self._in_conversation = True
                self._last_command_time = time.time()
                
                greetings = ["Hey! What can I do for you?", "I'm here! How can I help?", "Yes? What do you need?"]
                response = random.choice(greetings)
                self._update_response(response)
                self._update_status("Listening for command...")
                self.mic_button.set_state("listening")
                self.processor.speak(response)
                
                # Restart listener with longer phrase limit for commands
                self.listener.stop_listening()
                self.after(500, lambda: self.listener.start_listening(phrase_limit=10))
            return
        
        # In conversation mode - process command
        self._update_status("Processing...")
        self.mic_button.set_state("processing")
        
        # Remove wake word from command if present
        cmd = text
        for var in WAKE_WORD_VARIATIONS:
            cmd = cmd.replace(var, "").strip()
        
        if not cmd:
            self._update_response("I'm right here! What do you need?")
            self.processor.speak("I'm right here! What do you need?")
            self._update_status("Listening...")
            self.mic_button.set_state("listening")
            return
        
        # Process the command
        action_type, response = self.processor.process(cmd)
        self._update_response(response)
        self._add_to_history(cmd[:30] + "..." if len(cmd) > 30 else cmd, action_type != "unknown")
        
        if action_type == "exit":
            self.after(2000, self.quit)
            return
        
        self._last_command_time = time.time()
    
    def _on_listening_start(self):
        """Called when listening starts."""
        pass
    
    def _on_listening_stop(self):
        """Called when listening stops."""
        self.after(0, lambda: self.mic_button.set_state("idle"))
    
    def _on_speak_start(self):
        """Called when speaking starts."""
        self.after(0, lambda: self.mic_button.set_state("speaking"))
    
    def _on_speak_done(self):
        """Called when speaking ends."""
        if self._in_conversation:
            self.after(0, lambda: self.mic_button.set_state("listening"))
            self.after(0, lambda: self._update_status("Listening..."))
    
    def _on_error(self, error: str):
        """Handle errors."""
        print(f"[Error]: {error}")
        self.after(0, lambda: self.footer_status.configure(
            text=f"⚠ {error[:30]}",
            text_color=COLORS["accent_red"]
        ))
    
    def _toggle_listen_mode(self):
        """Toggle between listening and paused."""
        if self.listener.is_listening:
            self.listener.stop_listening()
            self._update_status("Paused")
            self.mic_button.set_state("idle")
        else:
            self._start_listening()
    
    def _set_mode(self, mode: str):
        """Set the listening mode."""
        if mode == "always":
            self._is_always_listen = True
            self.always_listen_btn.configure(
                fg_color=COLORS["accent_blue"],
                text_color=COLORS["text_primary"]
            )
            self.push_talk_btn.configure(
                fg_color=COLORS["bg_elevated"],
                text_color=COLORS["text_secondary"]
            )
            self._start_listening()
        else:
            self._is_always_listen = False
            self.always_listen_btn.configure(
                fg_color=COLORS["bg_elevated"],
                text_color=COLORS["text_secondary"]
            )
            self.push_talk_btn.configure(
                fg_color=COLORS["accent_blue"],
                text_color=COLORS["text_primary"]
            )
            self.listener.stop_listening()
            self._update_status("Hold mic button to talk")
            self.mic_button.set_state("idle")
    
    def _toggle_compact(self):
        """Toggle compact mode."""
        if self._is_compact:
            self.geometry("380x520")
            self.response_frame.pack(fill="x", pady=10)
            self.history_frame.pack(fill="x", pady=(10, 5))
            self.mode_frame.pack(fill="x", pady=10)
            self.footer.pack(fill="x", pady=(10, 0))
            self._is_compact = False
        else:
            self.response_frame.pack_forget()
            self.history_frame.pack_forget()
            self.mode_frame.pack_forget()
            self.footer.pack_forget()
            self.geometry("200x220")
            self._is_compact = True
    
    def _toggle_always_on_top(self):
        """Toggle always on top."""
        current = self.attributes("-topmost")
        self.attributes("-topmost", not current)
        
        if not current:
            self.pin_btn.configure(
                fg_color=COLORS["bg_elevated"],
                text_color=COLORS["accent_blue"]
            )
        else:
            self.pin_btn.configure(
                fg_color="transparent",
                text_color=COLORS["text_secondary"]
            )
    
    def _setup_tray(self):
        """Setup system tray icon."""
        # Create a simple icon
        icon_size = 64
        image = Image.new('RGBA', (icon_size, icon_size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Draw a blue circle
        draw.ellipse([4, 4, icon_size-4, icon_size-4], fill='#58a6ff')
        
        # Draw a white "T" 
        draw.text((icon_size//2 - 8, icon_size//2 - 16), "T", fill='white')
        
        menu = (
            item('Show', self._show_window),
            item('Exit', self._quit_app)
        )
        
        self.tray_icon = pystray.Icon("Titan", image, "Titan Voice Assistant", menu)
        
        # Run tray icon in background
        threading.Thread(target=self.tray_icon.run, daemon=True).start()
    
    def _show_window(self):
        """Show the window from tray."""
        self.after(0, self.deiconify)
        self.after(0, self.lift)
    
    def _quit_app(self):
        """Quit the application."""
        self.tray_icon.stop()
        self.after(0, self.quit)
    
    def destroy(self):
        """Clean up on close."""
        self.listener.stop_listening()
        if hasattr(self, 'tray_icon'):
            self.tray_icon.stop()
        super().destroy()


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    # Set appearance mode
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    # Create and run app
    app = TitanApp()
    
    try:
        app.mainloop()
    except KeyboardInterrupt:
        print("\n[Goodbye!]")
        sys.exit(0)
