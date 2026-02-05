"""
NLU Pipeline - Rule-Based Natural Language Understanding
=========================================================

A layered, deterministic NLU pipeline for voice command processing.
No ML/LLM - fully rule-based, CPU-friendly, and offline-capable.

CORE PHILOSOPHY: Never fail. Always help, infer, or ask.

Pipeline Layers:
1. Text Normalization & Typo Correction
2. Fuzzy Matching & Synonym Resolution  
3. Implicit Intent Detection
4. Slot/Query Extraction
5. Smart Fallback with Confidence Scoring
"""

import re
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Set, List, Tuple, Dict


# =============================================================================
# FUZZY MATCHING UTILITIES
# =============================================================================

def levenshtein_distance(s1: str, s2: str) -> int:
    """Calculate edit distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


def fuzzy_match(word: str, target: str, threshold: float = 0.7) -> bool:
    """Check if word fuzzy-matches target within threshold."""
    if not word or not target:
        return False
    word, target = word.lower(), target.lower()
    if word == target:
        return True
    if word in target or target in word:
        return True
    
    max_len = max(len(word), len(target))
    if max_len == 0:
        return False
    distance = levenshtein_distance(word, target)
    similarity = 1 - (distance / max_len)
    return similarity >= threshold


def get_closest_match(word: str, candidates: List[str], threshold: float = 0.6) -> Optional[str]:
    """Find the best matching candidate for a word."""
    if not word or not candidates:
        return None
    
    word = word.lower()
    best_match = None
    best_score = threshold
    
    for candidate in candidates:
        candidate_lower = candidate.lower()
        # Exact match
        if word == candidate_lower:
            return candidate
        # Prefix match (e.g., "vol" matches "volume")
        if candidate_lower.startswith(word) or word.startswith(candidate_lower):
            return candidate
        # Fuzzy match
        max_len = max(len(word), len(candidate_lower))
        if max_len > 0:
            distance = levenshtein_distance(word, candidate_lower)
            similarity = 1 - (distance / max_len)
            if similarity > best_score:
                best_score = similarity
                best_match = candidate
    
    return best_match


# Common typos and speech recognition errors
TYPO_CORRECTIONS: Dict[str, str] = {
    # Volume
    "volum": "volume", "volu": "volume", "voume": "volume", "volme": "volume",
    "volumne": "volume", "vlume": "volume", "valume": "volume",
    # Calculator
    "calclator": "calculator", "calcluator": "calculator", "calculater": "calculator",
    "calculaotr": "calculator", "calulator": "calculator", "calclater": "calculator",
    # YouTube
    "youtub": "youtube", "yotube": "youtube", "yuotube": "youtube", "utube": "youtube",
    "yourtube": "youtube", "youtue": "youtube", "youtbe": "youtube",
    # Chrome
    "chrom": "chrome", "crome": "chrome", "chrme": "chrome", "gogle chrome": "chrome",
    # Notepad
    "notepa": "notepad", "notpad": "notepad", "notepd": "notepad", "noetpad": "notepad",
    # Screenshot
    "screenshit": "screenshot", "screnshot": "screenshot", "screensht": "screenshot",
    "screenahot": "screenshot", "sceenshot": "screenshot",
    # Brightness
    "brightnes": "brightness", "brigtness": "brightness", "brighness": "brightness",
    "brightess": "brightness", "brihtness": "brightness",
    # Common apps
    "sptoify": "spotify", "spotfy": "spotify", "spotifi": "spotify",
    "discrd": "discord", "dicord": "discord", "disocrd": "discord",
    "setings": "settings", "settigns": "settings", "settngs": "settings",
    # Actions
    "opne": "open", "oepn": "open", "opn": "open",
    "colse": "close", "clsoe": "close", "cose": "close",
    "serach": "search", "seach": "search", "saerch": "search",
    "incrase": "increase", "increae": "increase", "incerase": "increase",
    "decrase": "decrease", "decreae": "decrease", "decerase": "decrease",
    # Misc
    "plese": "please", "plz": "please", "pls": "please",
    "helo": "hello", "hellow": "hello",
}


def correct_typos(text: str) -> str:
    """Apply typo corrections to text."""
    words = text.split()
    corrected = []
    for word in words:
        corrected.append(TYPO_CORRECTIONS.get(word, word))
    return ' '.join(corrected)


def extract_number(text: str) -> Optional[int]:
    """
    Extract a number/percentage from text.
    
    Examples:
        "set volume to 50%" -> 50
        "volume at 80 percent" -> 80
        "set brightness to 30" -> 30
        "fifty percent" -> 50
    """
    # Word to number mapping for spoken numbers
    word_to_num = {
        "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
        "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
        "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
        "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
        "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
        "eighty": 80, "ninety": 90, "hundred": 100,
        "twenty five": 25, "twenty-five": 25,
        "fifty percent": 50, "thirty percent": 30, "forty percent": 40,
        "seventy five": 75, "seventy-five": 75,
        "full": 100, "max": 100, "maximum": 100, "half": 50, "minimum": 0, "min": 0,
    }
    
    text_lower = text.lower()
    
    # Check for word numbers first
    for word, num in word_to_num.items():
        if word in text_lower:
            return num
    
    # Try to find numeric values with regex
    import re
    # Match patterns like "50%", "50 percent", "50"
    patterns = [
        r'(\d+)\s*%',           # 50%
        r'(\d+)\s*percent',     # 50 percent
        r'to\s+(\d+)',          # to 50
        r'at\s+(\d+)',          # at 50
        r'(\d+)\s*level',       # 50 level
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text_lower)
        if match:
            num = int(match.group(1))
            return min(100, max(0, num))  # Clamp to 0-100
    
    return None


# =============================================================================
# IMPLICIT INTENT PATTERNS
# =============================================================================

# Patterns that imply intent without explicit commands
# Format: (keywords_tuple, inferred_intent, extra_info)
IMPLICIT_PATTERNS = [
    # Volume - complaints about sound level
    (["too loud", "so loud", "very loud", "way too loud"], "volume_down", None),
    (["too quiet", "so quiet", "can't hear", "cant hear", "too soft"], "volume_up", None),
    (["music loud", "sound loud"], "volume_down", None),
    (["music quiet", "sound quiet"], "volume_up", None),
    
    # Brightness - visibility complaints
    (["too bright", "so bright", "eyes hurt", "too much light"], "brightness_down", None),
    (["too dark", "so dark", "can't see", "cant see", "too dim"], "brightness_up", None),
    (["screen dark", "display dark"], "brightness_up", None),
    (["screen bright"], "brightness_down", None),
    
    # Entertainment / boredom
    (["bored", "boring", "nothing to do", "entertain me"], "suggest_entertainment", None),
    (["want music", "some music", "play music", "music"], "media_play", None),
    (["want video", "some video", "watch video", "video"], "open_youtube", None),
    
    # Desktop / home screen
    (["home screen", "homescreen", "home page", "go home"], "show_desktop", None),
    (["show desktop", "see desktop", "desktop"], "show_desktop", None),
    (["minimize everything", "minimise everything", "hide everything", "hide all"], "show_desktop", None),
    
    # Quick actions
    (["what time", "current time", "time now", "the time"], "get_time", None),
    (["what date", "today's date", "todays date", "the date"], "get_date", None),
    (["who are you", "your name", "what are you"], "identity", None),
    (["thank you", "thanks", "thank u"], "thanks_response", None),
    (["good morning"], "greeting_morning", None),
    (["good afternoon"], "greeting_afternoon", None),
    (["good evening"], "greeting_evening", None),
    (["good night"], "greeting_night", None),
]


def match_implicit_intent(text: str) -> Optional[Tuple[str, Optional[str]]]:
    """
    Check if text matches any implicit intent patterns.
    Returns (intent_name, extra_info) or None.
    """
    text_lower = text.lower()
    for keywords, intent, extra in IMPLICIT_PATTERNS:
        for keyword in keywords:
            if keyword in text_lower:
                return (intent, extra)
    return None


# =============================================================================
# LAYER 1: TEXT NORMALIZATION
# =============================================================================

# Filler and polite words/phrases to remove
# These are matched as whole words/phrases only (word-boundary aware)
FILLER_PHRASES = [
    # Polite phrases (longer first)
    "could you please", "would you please", "can you please", "will you please",
    "could you kindly", "would you kindly", "can you kindly",
    "if you could", "if you can", "if you would",
    "i want you to", "i need you to", "i would like you to",
    "i want to", "i need to", "i would like to",
    "go ahead and", "when you can", "when you get a chance",
    "for me", "right now", "a bit", "a little",
]

# Single filler words - matched with word boundaries to avoid partial matches
FILLER_WORDS = [
    "please", "kindly",
    "hey", "hi", "hello",
    "bro", "buddy", "dude", "mate",
    "just", "quickly", "slowly", "once", "again",
    "immediately", "asap",
    "actually", "basically", "literally", "really", "definitely",
    "umm", "uh", "okay", "ok",
]

# Punctuation to remove
PUNCTUATION_PATTERN = re.compile(r'[?!.,;:\'"(){}\[\]]')


def normalize_text(text: str, wake_words: List[str]) -> str:
    """
    Layer 1: Normalize input text for consistent processing.
    
    Steps:
    1. Convert to lowercase
    2. Remove punctuation
    3. Strip wake words
    4. Apply typo corrections
    5. Remove filler phrases (exact match)
    6. Remove filler words (word-boundary aware)
    7. Collapse multiple spaces
    
    Args:
        text: Raw input text from speech recognition
        wake_words: List of wake word variations to strip
        
    Returns:
        Normalized text ready for intent detection
    """
    if not text:
        return ""
    
    # Step 1: Lowercase
    result = text.lower().strip()
    
    # Step 2: Remove punctuation
    result = PUNCTUATION_PATTERN.sub('', result)
    
    # Step 3: Strip wake words (longer variations first)
    sorted_wake_words = sorted(wake_words, key=len, reverse=True)
    for wake_word in sorted_wake_words:
        result = result.replace(wake_word.lower(), ' ')
    
    # Step 4: Apply typo corrections
    result = correct_typos(result)
    
    # Step 5: Remove filler phrases (exact substring match is fine for phrases)
    for phrase in FILLER_PHRASES:
        result = result.replace(phrase, ' ')
    
    # Step 6: Remove filler words using word boundaries (prevents partial matches)
    for word in FILLER_WORDS:
        # Use regex with word boundaries to avoid matching inside other words
        pattern = r'\b' + re.escape(word) + r'\b'
        result = re.sub(pattern, ' ', result)
    
    # Step 7: Collapse multiple spaces and strip
    result = ' '.join(result.split())
    
    return result.strip()


# =============================================================================
# LAYER 2: SYNONYM RESOLUTION
# =============================================================================

# Action verb synonym groups - maps synonyms to canonical action
ACTION_SYNONYMS = {
    "open": [
        "open", "launch", "start", "run", "bring up", 
        "load", "show", "display", "fire up", "pull up",
        "go to", "take me to", "navigate to", "navigate"
    ],
    "close": [
        "close", "stop", "exit", "quit", "end", "terminate",
        "kill", "shut down", "shut", "turn off"
    ],
    "search": [
        "search", "find", "look up", "lookup",
        "search for", "search on", "look for", "search up"
    ],
    "increase": [
        "increase", "raise", "turn up", "up", "louder", 
        "more", "higher", "boost"
    ],
    "decrease": [
        "decrease", "lower", "turn down", "down", "quieter",
        "less", "reduce", "softer"
    ],
    "mute": ["mute", "silence", "quiet"],
    "unmute": ["unmute", "unsilence"],
    "get": ["get", "tell", "what", "show", "give"],
    # Media control actions
    "play": ["play", "resume", "continue", "unpause", "start playing"],
    "pause": ["pause", "stop playing", "hold"],
    "skip": ["skip", "next", "next song", "next track", "skip song"],
    "previous": ["previous", "prev", "back", "previous song", "last song", "go back"],
    "find": ["find", "search", "look for", "locate", "where is"]
}

# Build reverse lookup: synonym -> canonical action
_SYNONYM_TO_ACTION = {}
for canonical, synonyms in ACTION_SYNONYMS.items():
    for syn in synonyms:
        _SYNONYM_TO_ACTION[syn] = canonical


# Target keyword sets - include speech recognition variations
WEBSITES = {
    # Search & Social
    "google", "bing", "duckduckgo", "yahoo", "youtube", "facebook", "instagram",
    "twitter", "x", "linkedin", "reddit", "pinterest", "snapchat", "tiktok",
    "tumblr", "quora", "medium",
    # Communication
    "gmail", "email", "mail", "outlook", "hotmail", "whatsapp", "telegram",
    "discord", "slack", "skype", "zoom", "teams",
    # Entertainment
    "netflix", "prime video", "amazon prime", "hotstar", "disney plus", "hulu",
    "twitch", "spotify", "soundcloud", "apple music", "crunchyroll", "imdb",
    # Shopping
    "amazon", "flipkart", "ebay", "myntra", "aliexpress", "etsy",
    # Dev & Tech
    "github", "git hub", "gitlab", "bitbucket", "stackoverflow", "stack overflow",
    "codepen", "replit", "kaggle", "leetcode", "hackerrank", "geeksforgeeks",
    "w3schools", "mdn", "npm", "pypi",
    # Productivity
    "drive", "google drive", "dropbox", "onedrive", "docs", "google docs",
    "sheets", "google sheets", "notion", "trello", "asana", "jira", "figma", "canva",
    # News & Info
    "wikipedia", "wiki", "bbc", "cnn", "news", "google news",
    # Education
    "coursera", "udemy", "edx", "khan academy", "skillshare", "duolingo",
    # AI Tools
    "chatgpt", "chat gpt", "openai", "claude", "gemini", "midjourney", "perplexity",
    # Finance
    "paypal", "paytm", "gpay", "google pay",
    # Misc
    "weather", "maps", "google maps", "translate", "calendar", "photos",
    # Common misrecognitions
    "you tube", "stack over flow", "linked in", "what's app", "whats app",
    "chat gtp", "insta", "fb", "yt"
}

APPLICATIONS = {
    # System apps
    "notepad", "calculator", "calc", "settings", "file explorer", "explorer",
    "paint", "task manager", "control panel", "cmd", "command prompt",
    "terminal", "powershell", "this pc", "my computer", "my pc",
    # Browsers
    "chrome", "google chrome", "edge", "microsoft edge", "firefox", "brave",
    "opera", "tor", "vivaldi", "waterfox",
    # Office
    "word", "microsoft word", "excel", "microsoft excel", "powerpoint", "ppt",
    # Dev tools
    "vscode", "vs code", "visual studio code", "visual studio", "android studio",
    "sublime", "sublime text", "atom", "pycharm", "intellij", "webstorm",
    "postman", "git bash", "docker", "wsl",
    # Communication
    "discord", "telegram", "slack", "zoom", "teams", "microsoft teams",
    "whatsapp desktop", "signal", "viber", "messenger", "skype",
    # Media
    "vlc", "spotify", "obs", "obs studio", "audacity", "groove", "movies",
    # Creative
    "photoshop", "adobe photoshop", "illustrator", "premiere", "premiere pro",
    "after effects", "gimp", "blender", "davinci resolve", "clipchamp", "canva",
    # Games
    "steam", "epic games", "epic", "origin", "ea", "ubisoft", "uplay",
    "battle net", "battlenet", "minecraft", "gog", "xbox",
    # Utilities
    "snipping tool", "snip", "magnifier", "sticky notes", "sticky", "clock",
    "alarm", "timer", "camera", "weather app", "news app", "maps app",
    "store", "microsoft store", "photos app",
    # File aliases
    "files", "my files", "file manager", "folder", "folders", "my folder",
    "downloads", "documents", "desktop", "pictures", "videos", "music",
    # Misc
    "notepad++", "notepad plus", "winrar", "7zip", "seven zip",
    # Common misrecognitions
    "note pad", "power shell", "power point", "vs cold", "v s code",
    "file explore", "task manger", "control penal", "dis cord", "calc you later"
}

SYSTEM_ENTITIES = {
    "volume", "sound", "audio", "music",
    "time", "date", "day",
    "brightness", "screen",
    "system", "computer", "pc"
}

ADMIN_KEYWORDS = {
    "shutdown", "shut down", "restart", "reboot",
    "log out", "logout", "sign out", "signout",
    "sleep", "hibernate", "power off", "poweroff",
    # Variations
    "switch off", "turn off computer", "turn off pc",
    "shut down computer", "shut down pc", "restart computer", "restart pc"
}

IDENTITY_KEYWORDS = {
    "who are you", "your name", "what are you", "introduce yourself",
    "what is your name", "whats your name"
}

HELP_KEYWORDS = {
    "help", "what can you do", "what you can do", "what do you do",
    "capabilities", "abilities", "features", "list commands", "commands"
}

TIME_KEYWORDS = {"time", "clock", "hour"}
DATE_KEYWORDS = {"date", "day", "today", "month", "year"}


def resolve_action(text: str) -> Optional[str]:
    """
    Layer 2: Resolve action verb from text to canonical form.
    
    Prioritizes the first action verb found in the text to handle
    cases like "open google" where both "open" and "google" could match.
    
    Args:
        text: Normalized text
        
    Returns:
        Canonical action verb or None if no action found
    """
    words = text.split()
    
    # Find the earliest action in the text
    earliest_pos = len(text) + 1
    earliest_action = None
    
    # Check all synonyms and find which appears first
    for syn, canonical in _SYNONYM_TO_ACTION.items():
        pos = text.find(syn)
        if pos != -1 and pos < earliest_pos:
            # Verify it's a word boundary match for single words
            if ' ' not in syn:  # single word synonym
                # Check if it's a whole word
                before = pos == 0 or text[pos-1] == ' '
                after = pos + len(syn) >= len(text) or text[pos + len(syn)] == ' '
                if before and after:
                    earliest_pos = pos
                    earliest_action = canonical
            else:
                # Multi-word synonym - substring match is fine
                earliest_pos = pos
                earliest_action = canonical
    
    return earliest_action


def find_targets(text: str) -> Tuple[Set[str], Set[str], Set[str]]:
    """
    Find all target keywords in text.
    
    Returns:
        Tuple of (websites, applications, system_entities) found
    """
    found_websites = set()
    found_apps = set()
    found_system = set()
    
    # Check each target set (handle multi-word targets)
    for target in WEBSITES:
        if target in text:
            found_websites.add(target)
    
    for target in APPLICATIONS:
        if target in text:
            found_apps.add(target)
    
    for target in SYSTEM_ENTITIES:
        if target in text:
            found_system.add(target)
    
    return found_websites, found_apps, found_system


# =============================================================================
# LAYER 3: INTENT DETECTION
# =============================================================================

class Intent(Enum):
    """All supported intents for command processing."""
    OPEN_WEBSITE = "open_website"
    OPEN_APPLICATION = "open_application"
    CLOSE_APPLICATION = "close_application"
    SEARCH_GOOGLE = "search_google"
    SEARCH_YOUTUBE = "search_youtube"
    CONTROL_VOLUME_UP = "control_volume_up"
    CONTROL_VOLUME_DOWN = "control_volume_down"
    CONTROL_VOLUME_MUTE = "control_volume_mute"
    CONTROL_VOLUME_UNMUTE = "control_volume_unmute"
    CONTROL_VOLUME_SET = "control_volume_set"
    CONTROL_BRIGHTNESS_UP = "control_brightness_up"
    CONTROL_BRIGHTNESS_DOWN = "control_brightness_down"
    CONTROL_BRIGHTNESS_SET = "control_brightness_set"
    # System toggles
    TOGGLE_WIFI = "toggle_wifi"
    TOGGLE_BLUETOOTH = "toggle_bluetooth"
    GET_BATTERY = "get_battery"
    # System Info
    GET_IP_ADDRESS = "get_ip_address"
    GET_RAM_USAGE = "get_ram_usage"
    GET_CPU_USAGE = "get_cpu_usage"
    GET_DISK_SPACE = "get_disk_space"
    GET_SYSTEM_INFO = "get_system_info"
    # File Operations
    FIND_FILE = "find_file"
    CREATE_FOLDER = "create_folder"
    EMPTY_RECYCLE_BIN = "empty_recycle_bin"
    OPEN_RECENT_FILES = "open_recent_files"
    # Clipboard
    CLIPBOARD_COPY = "clipboard_copy"
    CLIPBOARD_PASTE = "clipboard_paste"
    CLIPBOARD_READ = "clipboard_read"
    CLIPBOARD_CLEAR = "clipboard_clear"
    # Window Management
    WINDOW_MINIMIZE_ALL = "window_minimize_all"
    WINDOW_SWITCH = "window_switch"
    WINDOW_CLOSE = "window_close"
    WINDOW_SNAP_LEFT = "window_snap_left"
    WINDOW_SNAP_RIGHT = "window_snap_right"
    WINDOW_FULLSCREEN = "window_fullscreen"
    WINDOW_MAXIMIZE = "window_maximize"
    # Timer & Reminder
    SET_TIMER = "set_timer"
    SET_REMINDER = "set_reminder"
    STOPWATCH = "stopwatch"
    # Text Operations
    TYPE_TEXT = "type_text"
    TEXT_UNDO = "text_undo"
    TEXT_REDO = "text_redo"
    TEXT_SELECT_ALL = "text_select_all"
    TEXT_SAVE = "text_save"
    # Power Management
    POWER_SHUTDOWN = "power_shutdown"
    POWER_RESTART = "power_restart"
    POWER_SLEEP = "power_sleep"
    POWER_HIBERNATE = "power_hibernate"
    POWER_CANCEL_SHUTDOWN = "power_cancel_shutdown"
    # Calculations
    CALCULATE = "calculate"
    # Hotkeys
    HOTKEY_NEW_TAB = "hotkey_new_tab"
    HOTKEY_CLOSE_TAB = "hotkey_close_tab"
    HOTKEY_REFRESH = "hotkey_refresh"
    HOTKEY_ZOOM_IN = "hotkey_zoom_in"
    HOTKEY_ZOOM_OUT = "hotkey_zoom_out"
    HOTKEY_PRINT = "hotkey_print"
    # Media controls
    MEDIA_PLAY = "media_play"
    MEDIA_PAUSE = "media_pause"
    MEDIA_NEXT = "media_next"
    MEDIA_PREVIOUS = "media_previous"
    # Tab/Window controls
    FIND_TAB = "find_tab"
    # Standard
    GET_TIME = "get_time"
    GET_DATE = "get_date"
    ASSISTANT_IDENTITY = "assistant_identity"
    HELP_REQUEST = "help_request"
    ADMIN_COMMAND = "admin_command"
    EXIT_ASSISTANT = "exit_assistant"
    CONVERSATIONAL = "conversational"
    BROWSER_CONTROL = "browser_control"
    SCREEN_CONTROL = "screen_control"
    SEARCH_START_MENU = "search_start_menu"
    # Smart assistant
    SUGGEST_ENTERTAINMENT = "suggest_entertainment"
    THANKS_RESPONSE = "thanks_response"
    OPEN_YOUTUBE = "open_youtube"
    GREETING = "greeting"
    CLARIFY = "clarify"
    SEARCH_FALLBACK = "search_fallback"
    UNKNOWN = "unknown"


def detect_intent(
    normalized_text: str,
    action: Optional[str],
    websites: Set[str],
    apps: Set[str],
    system_entities: Set[str]
) -> Intent:
    """
    Layer 3: Detect intent from normalized text and resolved components.
    
    Uses pattern matching based on action + target combinations.
    
    Args:
        normalized_text: The normalized input text
        action: Resolved canonical action verb
        websites: Found website targets
        apps: Found application targets
        system_entities: Found system entity targets
        
    Returns:
        Detected Intent enum value
    """
    text = normalized_text
    
    # --- ADMIN COMMANDS (highest priority - block first) ---
    for admin_kw in ADMIN_KEYWORDS:
        if admin_kw in text:
            return Intent.ADMIN_COMMAND
    
    # --- EXIT COMMANDS ---
    exit_words = {"exit", "quit", "bye", "goodbye", "stop listening", "go away"}
    if any(word in text for word in exit_words) and "tab" not in text and "window" not in text:
        # But not "exit notepad" or similar - those are close app
        if not apps and action != "close":
            return Intent.EXIT_ASSISTANT
    
    # --- IDENTITY ---
    for identity_kw in IDENTITY_KEYWORDS:
        if identity_kw in text:
            return Intent.ASSISTANT_IDENTITY
    
    # --- HELP ---
    for help_kw in HELP_KEYWORDS:
        if help_kw in text:
            return Intent.HELP_REQUEST
    
    # --- TAB HOTKEYS (check early - before other close patterns) ---
    if any(w in text for w in ["close tab", "close this tab", "close the tab"]):
        return Intent.HOTKEY_CLOSE_TAB
    if any(w in text for w in ["new tab", "open tab", "open new tab"]):
        return Intent.HOTKEY_NEW_TAB
    
    # --- BROWSER CONTROLS (check early - "close tab" should not be "close application") ---
    # Note: Some patterns like "new tab", "close tab", "refresh" are now handled by 
    # specific HOTKEY intents - keeping only navigation patterns here
    browser_patterns = [
        # Tab navigation (keep these, handled by BROWSER_CONTROL handler)
        "next tab", "switch tab", "switch to next", "other tab",
        "previous tab", "prev tab", "last tab",
        # Page operations - keep back/forward (refresh is HOTKEY_REFRESH)
        "go back", "back", "go forward", "forward",
    ]
    for pattern in browser_patterns:
        if pattern in text:
            return Intent.BROWSER_CONTROL
    
    # --- FIND TAB (Chrome tab search) ---
    find_tab_patterns = [
        "find tab", "find the tab", "find my tab", "search tab", "search for tab",
        "where is tab", "where is the tab", "locate tab", "switch to tab",
        "find chrome tab", "which tab", "tab with"
    ]
    for pattern in find_tab_patterns:
        if pattern in text:
            return Intent.FIND_TAB
    
    # --- MEDIA CONTROLS (play/pause/skip) ---
    media_words = ["song", "music", "track", "spotify", "play", "pause", "resume",
                   "skip", "previous", "next song", "next track"]
    if any(mw in text for mw in media_words):
        # Play/Resume
        if action == "play" or "play" in text or "resume" in text or "continue" in text:
            return Intent.MEDIA_PLAY
        # Pause/Stop playing
        if action == "pause" or "pause" in text or "stop playing" in text:
            return Intent.MEDIA_PAUSE
        # Next/Skip
        if action == "skip" or "next song" in text or "next track" in text or "skip" in text:
            return Intent.MEDIA_NEXT
        # Previous
        if action == "previous" or "previous song" in text or "last song" in text or "prev" in text:
            return Intent.MEDIA_PREVIOUS
    
    # --- SCREEN CONTROLS (simplified - window ops now have specific intents) ---
    screen_patterns = [
        "lock screen", "lock computer", "lock pc", "lock my computer", "lock my pc",
        "screenshot", "screen shot", "capture screen", "take screenshot", "take a screenshot",
        "snip", "snipping", "print screen",
    ]
    for pattern in screen_patterns:
        if pattern in text:
            return Intent.SCREEN_CONTROL
    
    # --- OPEN/CLOSE ACTIONS (check before search to handle "open google" vs "search on google") ---
    # If we have an explicit open action with a website/app target, prioritize that
    if action == "open":
        if websites:
            return Intent.OPEN_WEBSITE
        if apps:
            return Intent.OPEN_APPLICATION
        # If no recognized target, might be unknown app
        return Intent.OPEN_APPLICATION
    
    if action == "close":
        # Make sure it's not a browser control before returning close_application
        return Intent.CLOSE_APPLICATION
    
    # --- SEARCH COMMANDS --- (after open/close to not override "open google")
    if action == "search" or ("search" in text and action != "open"):
        if "youtube" in text:
            return Intent.SEARCH_YOUTUBE
        return Intent.SEARCH_GOOGLE
    
    # --- VOLUME CONTROL ---
    volume_words = {"volume", "sound", "audio", "louder", "quieter"}
    if system_entities & {"volume", "sound", "audio"} or any(v in text for v in volume_words):
        # Check for max volume (e.g., "volume max", "full volume", "maximum volume")
        if any(w in text for w in ["max", "maximum", "full", "highest", "100", "all the way"]):
            return Intent.CONTROL_VOLUME_SET  # Will use 100
        # Check for min volume (e.g., "volume min", "minimum volume")
        if any(w in text for w in ["min", "minimum", "lowest", "zero"]):
            return Intent.CONTROL_VOLUME_SET  # Will use 0
        # Check for custom level (e.g., "set volume to 50%")
        if any(w in text for w in ["set", "to", "at", "percent", "%"]):
            num = extract_number(text)
            if num is not None:
                return Intent.CONTROL_VOLUME_SET
        if action == "mute" or "mute" in text:
            return Intent.CONTROL_VOLUME_MUTE
        if action == "unmute" or "unmute" in text:
            return Intent.CONTROL_VOLUME_UNMUTE
        if action == "increase" or any(w in text for w in ["up", "louder", "raise", "increase"]):
            return Intent.CONTROL_VOLUME_UP
        if action == "decrease" or any(w in text for w in ["down", "quieter", "lower", "decrease"]):
            return Intent.CONTROL_VOLUME_DOWN
    
    # --- BRIGHTNESS CONTROL (expanded with more patterns) ---
    brightness_words = ["brightness", "bright", "dim", "dimmer", "brighter", "screen light"]
    if any(bw in text for bw in brightness_words):
        # Check for max brightness (e.g., "brightness max", "full brightness")
        if any(w in text for w in ["max", "maximum", "full", "highest", "100", "all the way"]):
            return Intent.CONTROL_BRIGHTNESS_SET  # Will use 100
        # Check for min brightness (e.g., "brightness min", "minimum brightness")
        if any(w in text for w in ["min", "minimum", "lowest", "zero", "0"]):
            return Intent.CONTROL_BRIGHTNESS_SET  # Will use 0
        # Check for custom level (e.g., "set brightness to 50%")
        if any(w in text for w in ["set", "to", "at", "percent", "%"]):
            num = extract_number(text)
            if num is not None:
                return Intent.CONTROL_BRIGHTNESS_SET
        # Increase
        if any(w in text for w in ["up", "increase", "raise", "brighter", "more", "higher"]):
            return Intent.CONTROL_BRIGHTNESS_UP
        # Decrease
        if any(w in text for w in ["down", "decrease", "lower", "dimmer", "dim", "less", "reduce"]):
            return Intent.CONTROL_BRIGHTNESS_DOWN
        # Default to increase if just "brightness" mentioned
        if action == "increase":
            return Intent.CONTROL_BRIGHTNESS_UP
        if action == "decrease":
            return Intent.CONTROL_BRIGHTNESS_DOWN
    
    # --- WIFI CONTROL ---
    wifi_words = ["wifi", "wi-fi", "wi fi", "wireless", "internet"]
    if any(w in text for w in wifi_words):
        if any(w in text for w in ["on", "enable", "turn on", "connect", "activate"]):
            return Intent.TOGGLE_WIFI
        if any(w in text for w in ["off", "disable", "turn off", "disconnect", "deactivate"]):
            return Intent.TOGGLE_WIFI
    
    # --- BLUETOOTH CONTROL ---
    bluetooth_words = ["bluetooth", "blue tooth"]
    if any(w in text for w in bluetooth_words):
        if any(w in text for w in ["on", "enable", "turn on", "connect", "activate"]):
            return Intent.TOGGLE_BLUETOOTH
        if any(w in text for w in ["off", "disable", "turn off", "disconnect", "deactivate"]):
            return Intent.TOGGLE_BLUETOOTH
    
    # --- BATTERY STATUS ---
    battery_words = ["battery", "charge", "power level", "how much battery", "battery level", "battery status"]
    if any(w in text for w in battery_words):
        if any(w in text for w in ["what", "how", "check", "tell", "show", "status", "level", "percent"]):
            return Intent.GET_BATTERY
    
    # --- SYSTEM INFO ---
    if any(w in text for w in ["ip address", "my ip", "ip"]) and any(w in text for w in ["what", "show", "get", "tell"]):
        return Intent.GET_IP_ADDRESS
    if any(w in text for w in ["ram", "memory"]) and any(w in text for w in ["usage", "using", "how much", "check"]):
        return Intent.GET_RAM_USAGE
    if any(w in text for w in ["cpu", "processor"]) and any(w in text for w in ["usage", "using", "how much", "check", "load"]):
        return Intent.GET_CPU_USAGE
    if any(w in text for w in ["disk space", "storage space", "disk usage", "storage left", "drive space", "free space"]) or (any(w in text for w in ["disk", "storage", "drive"]) and any(w in text for w in ["how much", "check", "free", "available", "left"])):
        return Intent.GET_DISK_SPACE
    if any(w in text for w in ["system info", "system information", "pc info", "computer info", "specs", "specifications"]):
        return Intent.GET_SYSTEM_INFO
    
    # --- FILE OPERATIONS ---
    if any(w in text for w in ["find file", "search file", "locate file", "where is"]):
        return Intent.FIND_FILE
    if any(w in text for w in ["create folder", "make folder", "new folder", "create directory"]):
        return Intent.CREATE_FOLDER
    if any(w in text for w in ["empty recycle", "clear recycle", "empty trash", "clear trash", "delete trash"]):
        return Intent.EMPTY_RECYCLE_BIN
    if any(w in text for w in ["recent files", "recent documents", "recently opened"]):
        return Intent.OPEN_RECENT_FILES
    
    # --- CLIPBOARD ---
    if any(w in text for w in ["copy that", "copy this", "copy selection", "copy text"]):
        return Intent.CLIPBOARD_COPY
    if "paste" in text and any(w in text for w in ["paste", "paste that", "paste it", "paste here"]):
        return Intent.CLIPBOARD_PASTE
    if any(w in text for w in ["what did i copy", "clipboard", "show clipboard", "read clipboard"]):
        return Intent.CLIPBOARD_READ
    if any(w in text for w in ["clear clipboard", "empty clipboard"]):
        return Intent.CLIPBOARD_CLEAR
    
    # --- WINDOW MANAGEMENT ---
    if any(w in text for w in ["minimize all", "minimize everything", "show desktop"]):
        return Intent.WINDOW_MINIMIZE_ALL
    if any(w in text for w in ["switch window", "next window", "alt tab", "switch app"]):
        return Intent.WINDOW_SWITCH
    if any(w in text for w in ["close window", "close this", "alt f4"]) and "tab" not in text:
        return Intent.WINDOW_CLOSE
    if any(w in text for w in ["snap left", "window left", "move left"]):
        return Intent.WINDOW_SNAP_LEFT
    if any(w in text for w in ["snap right", "window right", "move right"]):
        return Intent.WINDOW_SNAP_RIGHT
    if any(w in text for w in ["full screen", "fullscreen", "maximize screen"]):
        return Intent.WINDOW_FULLSCREEN
    if any(w in text for w in ["maximize", "maximize window"]):
        return Intent.WINDOW_MAXIMIZE
    
    # --- TIMER & REMINDER ---
    if any(w in text for w in ["set timer", "timer for", "start timer", "countdown"]):
        return Intent.SET_TIMER
    if any(w in text for w in ["remind me", "set reminder", "reminder"]):
        return Intent.SET_REMINDER
    if any(w in text for w in ["stopwatch", "stop watch"]):
        return Intent.STOPWATCH
    
    # --- TEXT OPERATIONS ---
    if text.startswith("type ") or any(w in text for w in ["type this", "write this"]):
        return Intent.TYPE_TEXT
    if any(w in text for w in ["undo", "undo that"]):
        return Intent.TEXT_UNDO
    if any(w in text for w in ["redo", "redo that"]):
        return Intent.TEXT_REDO
    if any(w in text for w in ["select all", "select everything"]):
        return Intent.TEXT_SELECT_ALL
    if any(w in text for w in ["save", "save this", "save file", "ctrl s"]):
        return Intent.TEXT_SAVE
    
    # --- POWER MANAGEMENT ---
    if any(w in text for w in ["shut down", "shutdown", "turn off computer", "turn off pc"]):
        if any(w in text for w in ["cancel", "stop", "abort"]):
            return Intent.POWER_CANCEL_SHUTDOWN
        return Intent.POWER_SHUTDOWN
    if any(w in text for w in ["restart", "reboot", "restart pc", "restart computer"]):
        return Intent.POWER_RESTART
    if any(w in text for w in ["sleep", "go to sleep", "sleep mode"]) and "stop" not in text:
        return Intent.POWER_SLEEP
    if any(w in text for w in ["hibernate", "hibernation"]):
        return Intent.POWER_HIBERNATE
    if any(w in text for w in ["cancel shutdown", "stop shutdown", "abort shutdown"]):
        return Intent.POWER_CANCEL_SHUTDOWN
    
    # --- CALCULATIONS ---
    math_patterns = ["what is", "what's", "calculate", "how much is", "plus", "minus", "times", "divided", "multiply", "add", "subtract"]
    if any(p in text for p in math_patterns) and any(c.isdigit() for c in text):
        return Intent.CALCULATE
    if any(w in text for w in ["percent of", "% of", "percentage"]):
        return Intent.CALCULATE
    
    # --- HOTKEYS ---
    if any(w in text for w in ["new tab", "open tab", "open new tab"]):
        return Intent.HOTKEY_NEW_TAB
    if any(w in text for w in ["close tab", "close this tab"]):
        return Intent.HOTKEY_CLOSE_TAB
    if any(w in text for w in ["refresh", "reload", "reload page"]):
        return Intent.HOTKEY_REFRESH
    if any(w in text for w in ["zoom in", "make bigger", "increase zoom"]):
        return Intent.HOTKEY_ZOOM_IN
    if any(w in text for w in ["zoom out", "make smaller", "decrease zoom"]):
        return Intent.HOTKEY_ZOOM_OUT
    if any(w in text for w in ["print", "print this", "print page"]):
        return Intent.HOTKEY_PRINT
    
    # --- TIME/DATE ---
    if any(kw in text for kw in TIME_KEYWORDS) and action == "get":
        return Intent.GET_TIME
    if any(kw in text for kw in DATE_KEYWORDS) and action == "get":
        return Intent.GET_DATE
    # Also handle "what time" / "what date" patterns
    if "time" in text and ("what" in text or "tell" in text):
        return Intent.GET_TIME
    if ("date" in text or "today" in text or "day" in text) and ("what" in text or "tell" in text):
        return Intent.GET_DATE
    
    # (Open/Close actions already handled above)
    
    # --- IMPLICIT OPEN: Just saying "calculator" or "youtube" etc. ---
    # If the normalized text IS a known app/website name (and nothing else), treat as "open"
    text_stripped = text.strip()
    if text_stripped in APPLICATIONS or text_stripped in WEBSITES:
        if text_stripped in WEBSITES:
            return Intent.OPEN_WEBSITE
        else:
            return Intent.OPEN_APPLICATION
    
    # --- CONVERSATIONAL ---
    conversational_patterns = [
        "how are you", "good morning", "good afternoon", "good evening", "good night",
        "thank you", "thanks", "hello", "hi there", "whats up", "what's up",
        "tell me a joke", "joke", "tell me something", "tell me a fact",
        "i love you", "youre awesome", "you are awesome", "good job",
        "im bored", "i am bored", "im tired", "i am tired",
        "sing", "weather", "reminder", "play a game", "calculate",
        "who made you", "who created you", "who built you"
    ]
    for pattern in conversational_patterns:
        if pattern in text:
            return Intent.CONVERSATIONAL
    
    return Intent.UNKNOWN


# =============================================================================
# LAYER 4: SLOT / QUERY EXTRACTION
# =============================================================================

# Words/phrases to remove when extracting search queries
# These will be removed using word-boundary-aware matching
SEARCH_STRIP_PHRASES = [
    "search for", "look for", "look up", "search on", "on google", "on youtube",
    "on the internet", "search up"
]
SEARCH_STRIP_WORDS = [
    "search", "find", "lookup", "google", "youtube", "about", "online"
]


def extract_search_query(text: str) -> str:
    """
    Layer 4: Extract search query from normalized text.
    
    Removes action words and platform words to get the actual query.
    Uses word-boundary-aware matching to avoid partial word removal.
    
    Args:
        text: Normalized text containing search command
        
    Returns:
        Extracted search query
    """
    result = text
    
    # Remove phrases first (exact substring match is fine for multi-word phrases)
    for phrase in SEARCH_STRIP_PHRASES:
        result = result.replace(phrase, ' ')
    
    # Remove single words using word boundaries (prevents stripping "on" from "python")
    for word in SEARCH_STRIP_WORDS:
        pattern = r'\b' + re.escape(word) + r'\b'
        result = re.sub(pattern, ' ', result)
    
    # Clean up
    result = ' '.join(result.split()).strip()
    
    return result


def extract_target(text: str, websites: Set[str], apps: Set[str]) -> Optional[str]:
    """
    Layer 4: Extract the primary target from text.
    
    Returns the first matching target found.
    """
    # Prefer more specific matches (longer names first)
    all_targets = list(websites) + list(apps)
    all_targets.sort(key=len, reverse=True)
    
    for target in all_targets:
        if target in text:
            return target
    
    # Try to extract unknown target after action word
    words = text.split()
    for i, word in enumerate(words):
        if word in ["open", "launch", "start", "close", "quit", "exit"]:
            if i + 1 < len(words):
                return ' '.join(words[i + 1:])
    
    return None


def extract_browser_action(text: str) -> Optional[str]:
    """Extract specific browser action from text."""
    actions = {
        # Close tab variations
        "close tab": "close_tab",
        "close this tab": "close_tab",
        "close that tab": "close_tab",
        "close the tab": "close_tab",
        "close current tab": "close_tab",
        "this tab": "close_tab",  # "close this tab" or just "this tab" implies close
        "that tab": "close_tab",
        "current tab": "close_tab",
        # New tab
        "new tab": "new_tab",
        "open tab": "new_tab",
        "open new tab": "new_tab",
        # Tab switching
        "next tab": "next_tab",
        "switch tab": "next_tab",
        "switch to next": "next_tab",
        "other tab": "next_tab",
        "previous tab": "prev_tab",
        "prev tab": "prev_tab",
        "last tab": "prev_tab",
        # Navigation
        "refresh": "refresh",
        "reload": "refresh",
        "refresh page": "refresh",
        "reload page": "refresh",
        "go back": "back",
        "back": "back",
        "go forward": "forward",
        "forward": "forward",
        # Window
        "close window": "close_window",
        "close this window": "close_window",
        "close the window": "close_window"
    }
    for pattern, action in actions.items():
        if pattern in text:
            return action
    return None


def extract_screen_action(text: str) -> Optional[str]:
    """Extract specific screen action from text (supports UK/US spellings)."""
    if "lock" in text:
        return "lock"
    if "screenshot" in text or "capture" in text or "screen shot" in text or "snip" in text:
        return "screenshot"
    # Minimize all / show desktop (US + UK)
    if any(p in text for p in ["minimize all", "minimise all", "show desktop", "go to desktop",
                                "minimize everything", "minimise everything"]):
        return "show_desktop"
    # Full screen
    if "full screen" in text or "fullscreen" in text:
        return "fullscreen"
    # Maximize (US + UK)
    if "maximize" in text or "maximise" in text:
        return "maximize"
    # Minimize (US + UK)
    if "minimize" in text or "minimise" in text:
        return "minimize"
    return None


# =============================================================================
# LAYER 5: PIPELINE ORCHESTRATION
# =============================================================================

@dataclass
class NLUResult:
    """Result of NLU pipeline processing with confidence and fallback support."""
    original: str
    normalized: str
    action: Optional[str]
    intent: Intent
    target: Optional[str]
    query: Optional[str]
    extra: Optional[str] = None  # For browser/screen action specifics
    confidence: float = 1.0  # 0.0 to 1.0 - how confident we are in the intent
    suggestions: List[str] = field(default_factory=list)  # Clarifying options
    fallback_action: Optional[str] = None  # "search", "clarify", "suggest"
    
    def __repr__(self):
        return (
            f"NLUResult(intent={self.intent.value}, "
            f"action={self.action}, target={self.target}, "
            f"query={self.query!r}, confidence={self.confidence})"
        )


def process_nlu(text: str, wake_words: List[str]) -> NLUResult:
    """
    Process text through the full NLU pipeline with smart fallback.
    
    PHILOSOPHY: Never fail. Always help, infer, or ask.
    
    Pipeline:
    1. Text Normalization (with typo correction)
    2. Implicit Intent Detection (sentiment-based)
    3. Synonym Resolution
    4. Target Detection
    5. Intent Classification
    6. Slot Extraction
    7. Smart Fallback (if UNKNOWN)
    
    Args:
        text: Raw input text from speech recognition
        wake_words: List of wake word variations to strip
        
    Returns:
        NLUResult with all extracted information and fallback support
    """
    if not text:
        return NLUResult(
            original="",
            normalized="",
            action=None,
            intent=Intent.UNKNOWN,
            target=None,
            query=None,
            extra=None,
            confidence=0.0,
            suggestions=["Try saying 'help' to see what I can do."],
            fallback_action="suggest"
        )
    
    # Layer 1: Normalize (includes typo correction)
    normalized = normalize_text(text, wake_words)
    
    # Layer 1.5: Check for implicit intent FIRST (before pattern matching)
    implicit_result = match_implicit_intent(normalized)
    if implicit_result:
        intent_name, extra_info = implicit_result
        
        # Map implicit intent names to Intent enum
        implicit_intent_map = {
            "volume_down": (Intent.CONTROL_VOLUME_DOWN, None),
            "volume_up": (Intent.CONTROL_VOLUME_UP, None),
            "brightness_down": (Intent.CONTROL_BRIGHTNESS_DOWN, None),
            "brightness_up": (Intent.CONTROL_BRIGHTNESS_UP, None),
            "suggest_entertainment": (Intent.SUGGEST_ENTERTAINMENT, None),
            "media_play": (Intent.MEDIA_PLAY, None),
            "open_youtube": (Intent.OPEN_YOUTUBE, None),
            "show_desktop": (Intent.SCREEN_CONTROL, "show_desktop"),
            "get_time": (Intent.GET_TIME, None),
            "get_date": (Intent.GET_DATE, None),
            "identity": (Intent.ASSISTANT_IDENTITY, None),
            "thanks_response": (Intent.THANKS_RESPONSE, None),
            "greeting_morning": (Intent.GREETING, "morning"),
            "greeting_afternoon": (Intent.GREETING, "afternoon"),
            "greeting_evening": (Intent.GREETING, "evening"),
            "greeting_night": (Intent.GREETING, "night"),
        }
        
        if intent_name in implicit_intent_map:
            mapped_intent, mapped_extra = implicit_intent_map[intent_name]
            return NLUResult(
                original=text,
                normalized=normalized,
                action=None,
                intent=mapped_intent,
                target=None,
                query=None,
                extra=mapped_extra,
                confidence=0.85,  # Slightly lower since it's implicit
                suggestions=[],
                fallback_action=None
            )
    
    # Layer 2: Resolve action
    action = resolve_action(normalized)
    
    # Layer 2: Find targets
    websites, apps, system_entities = find_targets(normalized)
    
    # Layer 3: Detect intent
    intent = detect_intent(normalized, action, websites, apps, system_entities)
    
    # Layer 4: Extract slots based on intent
    target = None
    query = None
    extra = None
    
    if intent in (Intent.SEARCH_GOOGLE, Intent.SEARCH_YOUTUBE):
        query = extract_search_query(normalized)
    
    if intent in (Intent.OPEN_WEBSITE, Intent.OPEN_APPLICATION, Intent.CLOSE_APPLICATION):
        target = extract_target(normalized, websites, apps)
    
    if intent == Intent.BROWSER_CONTROL:
        extra = extract_browser_action(normalized)
    
    if intent == Intent.SCREEN_CONTROL:
        extra = extract_screen_action(normalized)
    
    # Layer 5: Smart Fallback if UNKNOWN
    confidence = 1.0
    suggestions = []
    fallback_action = None
    
    if intent == Intent.UNKNOWN:
        # Try to infer what the user wants and provide helpful fallback
        confidence = 0.3
        
        # Check for partial keyword matches to suggest
        keywords_found = []
        
        # Check for any recognizable keywords
        keyword_hints = {
            "volume": ["increase volume", "decrease volume", "mute"],
            "bright": ["increase brightness", "decrease brightness"],
            "open": ["open an app", "open a website"],
            "close": ["close an app", "close a tab"],
            "search": ["search on Google", "search on YouTube"],
            "screen": ["take a screenshot", "lock screen", "show desktop"],
            "tab": ["close tab", "new tab", "switch tabs"],
            "music": ["play music", "pause music", "next track"],
        }
        
        for keyword, related_actions in keyword_hints.items():
            if keyword in normalized:
                keywords_found.extend(related_actions[:2])  # Max 2 suggestions per keyword
        
        if keywords_found:
            # We found some relevant keywords - ask for clarification
            suggestions = keywords_found[:3]  # Max 3 suggestions
            fallback_action = "clarify"
            confidence = 0.5
        else:
            # No keywords recognized - offer to search
            fallback_action = "search"
            suggestions = [f"search for '{normalized}'"]
            query = normalized  # Use the whole normalized text as search query
    
    return NLUResult(
        original=text,
        normalized=normalized,
        action=action,
        intent=intent,
        target=target,
        query=query,
        extra=extra,
        confidence=confidence,
        suggestions=suggestions,
        fallback_action=fallback_action
    )


# =============================================================================
# DEBUG / TEST UTILITIES
# =============================================================================

def debug_nlu(text: str, wake_words: List[str] = None) -> None:
    """Debug helper to trace NLU pipeline processing."""
    if wake_words is None:
        wake_words = ["hey titan", "titan"]
    
    print(f"\n{'='*60}")
    print(f"INPUT: {text!r}")
    print(f"{'='*60}")
    
    result = process_nlu(text, wake_words)
    
    print(f"Normalized: {result.normalized!r}")
    print(f"Action:     {result.action}")
    print(f"Intent:     {result.intent.value}")
    print(f"Target:     {result.target}")
    print(f"Query:      {result.query!r}")
    print(f"Extra:      {result.extra}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    # Test examples
    test_phrases = [
        "Hey Titan, could you please open Google for me?",
        "open youtube and search for python tutorials",
        "can you bring up the calculator",
        "search for machine learning courses on google",
        "find python decorators",
        "close notepad now",
        "what time is it",
        "tell me today's date",
        "who are you",
        "what can you do",
        "make it louder",
        "volume up please",
        "mute the sound",
        "shutdown the computer",
        "restart my pc",
        "close the tab",
        "take a screenshot",
    ]
    
    wake_words = ["hey titan", "titan", "hey tighten"]
    
    for phrase in test_phrases:
        debug_nlu(phrase, wake_words)
