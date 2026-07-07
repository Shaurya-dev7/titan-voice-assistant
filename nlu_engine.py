"""
NLU Engine - 7-Layer Deterministic NLP Pipeline for Titan
=========================================================

1. Normalization (Rules)
2. Tokenization & Lemmatization (spaCy)
3. Fuzzy Matching (rapidfuzz)
4. Action/Target Resolution (Synonyms)
5. Entity Extraction (Regex/spaCy)
6. Intent Scoring (+3/+2/+1)
7. Best Guess Resolution
"""

import re
import spacy
from rapidfuzz import process, fuzz
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple, Set

# ==================================================================================
# CONFIGURATION & CONSTANTS
# ==================================================================================

# Load spaCy model (user must have 'en_core_web_sm' installed)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("[WARNING] spaCy model 'en_core_web_sm' not found. Downloading...")
    from spacy.cli import download
    download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

FILLERS = {
    "please", "kindly", "could you", "would you", "can you", "will you",
    "just", "maybe", "hey", "hi", "hello", "ok", "okay", "so", "actually",
    "basically", "literally", "titan", "bro", "buddy"
}

ACTION_SYNONYMS = {
    "open": ["launch", "start", "run", "load", "show", "play"],
    "close": ["stop", "exit", "quit", "terminate", "kill", "shut down"],
    "search": ["find", "lookup", "google", "look for"],
    "increase": ["raise", "louder", "up", "boost", "turn up"],
    "decrease": ["lower", "quiet", "down", "reduce", "turn down"],
    "mute": ["silence", "shutup"],
    "unmute": ["speak", "talk"],
    "browser_back": ["go back", "previous page"],
    "browser_forward": ["go forward", "next page"],
}

# Invert for O(1) lookup
SYNONYM_MAP = {}
for action, synonyms in ACTION_SYNONYMS.items():
    SYNONYM_MAP[action] = action  # Self-map
    for syn in synonyms:
        SYNONYM_MAP[syn] = action

class Intent(Enum):
    OPEN_APP = "open_app"
    CLOSE_APP = "close_app"
    SEARCH_WEB = "search_web"
    SYSTEM_CONTROL = "system_control"      # Volume, Brightness using standardized controls
    SYSTEM_QUERY = "system_query"          # CPU, RAM, Battery
    PROCESS_CONTROL = "process_control"    # Kill, Terminate
    MEDIA_CONTROL = "media_control"
    BROWSER_CONTROL = "browser_control"
    ADMIN_COMMAND = "admin_command"
    UNKNOWN = "unknown"

@dataclass
class NLUResult:
    original_text: str
    normalized_text: str
    intent: Intent
    action: Optional[str] = None
    target: Optional[str] = None
    confidence: float = 0.0
    parameters: Dict[str, any] = field(default_factory=dict)
    guess_explanation: str = ""

# ==================================================================================
# LAYER 1: NORMALIZATION
# ==================================================================================

def normalize_text(text: str) -> str:
    """
    Layer 1: Normalization
    - Lowercase
    - Strip punctuation
    - Remove fillers/Stop words
    - Typos (todo)
    """
    if not text: return ""
    text = text.lower().strip()
    
    # Remove punctuation
    text = re.sub(r'[^\w\s]', '', text)
    
    # Remove fillers (exact match)
    words = text.split()
    filtered = [w for w in words if w not in FILLERS]
    return " ".join(filtered)

# ==================================================================================
# LAYER 2: TOKENIZATION & LEMMATIZATION (spaCy)
# ==================================================================================

def analyze_text(text: str):
    """
    Layer 2: spaCy Analysis
    Returns doc object with linguistic features.
    """
    return nlp(text)

# ==================================================================================
# LAYER 3: FUZZY MATCHING (rapidfuzz)
# ==================================================================================

def fuzzy_match_action(word: str) -> Tuple[Optional[str], int]:
    """
    Layer 3: Fuzzy Action Matching
    Returns (canonical_action, score)
    """
    # Use RAPIDFUZZ to find best match in SYNONYM_MAP keys
    match = process.extractOne(word, SYNONYM_MAP.keys(), scorer=fuzz.WRatio)
    if match:
        candidate, score, _ = match
        if score >= 80: # Threshold
            return SYNONYM_MAP[candidate], score
    return None, 0

# ==================================================================================
# LAYER 4 & 5: RESOLUTION & ENTITY EXTRACTION
# ==================================================================================

def extract_number(text: str) -> Optional[int]:
    """Extract numeric values for volume/brightness."""
    # Simple regex for now
    match = re.search(r'\b(\d+)\b', text)
    if match:
        return int(match.group(1))
    
    # Word-to-num mapping (basic)
    word_nums = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, 
                 "ten": 10, "twenty": 20, "thirty": 30, "fifty": 50, 
                 "hundred": 100, "full": 100, "half": 50, "max": 100, "min": 0}
    for w, n in word_nums.items():
        if w in text: return n
    return None

def resolve_entities(doc) -> Tuple[Set[str], Set[str], Optional[int]]:
    """
    Layer 4/5: Extract targets and parameters.
    Returns (websites, apps, number)
    """
    # Define known targets (could be imported from config)
    websites = {"google", "youtube", "reddit", "github", "gmail", "facebook", "twitter"}
    apps = {"notepad", "calculator", "chrome", "edge", "settings", "explorer", "paint", "spotify", "discord"}
    
    found_websites = set()
    found_apps = set()
    
    # Check tokens/lemmas against known lists
    for token in doc:
        lemma = token.lemma_
        if lemma in websites:
            found_websites.add(lemma)
        if lemma in apps:
            found_apps.add(lemma)
            
    number = extract_number(doc.text)
    return found_websites, found_apps, number

# ==================================================================================
# LAYER 6: INTENT SCORING
# ==================================================================================

def score_intent(normalized: str, doc) -> NLUResult:
    """
    Layer 6: Intent Scoring System
    +3 Action Match
    +2 Target Match
    +1 Context Match
    """
    # 1. Action Detection
    best_action = None
    best_action_score = 0
    
    for token in doc:
        action, score = fuzzy_match_action(token.text)
        if action and score > best_action_score:
            best_action = action
            best_action_score = score
            
    # 2. Entity Resolution
    websites, apps, number = resolve_entities(doc)
    
    # 3. Explicit Intent Logic (Scoring based)
    # Default to UNKNOWN
    detected_intent = Intent.UNKNOWN
    confidence = 0.0
    
    # ==================================================================================
    # LAYER 6: WEIGHTED MATRIX SCORING
    # ==================================================================================
    """
    Weighted Matrix:
    - Verb Match: +4
    - Object/Target Match: +3
    - Context Match: +2
    - Fuzzy Match: +1.5
    - Negation: -10 (or switch to CANCEL)
    """

    # 1. Negation Detection
    # If "don't", "stop", "not", "never" is present near action
    is_negative = any(x in normalized for x in ["dont", "do not", "never", "stop", "not"])
    if is_negative:
        # We can either return UNKNOWN or a specific CANCEL intent
        # For safety, let's just return low confidence UNKNOWN for now
        # unless it's "stop" which might be STOP_AUDIO
        if "stop" in normalized and not "starting" in normalized:
             # Could be stop music
             pass # Let it proceed to see if it's media_control
        else:
             print(f"[NLU] Negation detected in '{normalized}'. Dropping confidence.")
             return NLUResult(doc.text, normalized, Intent.UNKNOWN, confidence=0.0)

    # 2. Score Candidates
    candidates = {} # Intent -> Score

    # VERB MATCHING (+4)
    if best_action:
        if best_action == "open":
            candidates[Intent.OPEN_APP] = candidates.get(Intent.OPEN_APP, 0) + 4
        elif best_action == "close":
            candidates[Intent.CLOSE_APP] = candidates.get(Intent.CLOSE_APP, 0) + 4
        elif best_action == "search":
            candidates[Intent.SEARCH_WEB] = candidates.get(Intent.SEARCH_WEB, 0) + 4
        elif best_action in ["increase", "decrease", "mute", "unmute"]:
            candidates[Intent.SYSTEM_CONTROL] = candidates.get(Intent.SYSTEM_CONTROL, 0) + 4
        elif best_action == "kill":
            candidates[Intent.PROCESS_CONTROL] = candidates.get(Intent.PROCESS_CONTROL, 0) + 4

    # OBJECT/TARGET MATCHING (+3)
    if websites:
        # Websites strongly suggest Search or Open Web
        candidates[Intent.SEARCH_WEB] = candidates.get(Intent.SEARCH_WEB, 0) + 3
        candidates[Intent.OPEN_APP] = candidates.get(Intent.OPEN_APP, 0) + 2 # Slightly less than search if explicit url
    if apps:
        candidates[Intent.OPEN_APP] = candidates.get(Intent.OPEN_APP, 0) + 3
    
    # System Keywords
    if any(x in normalized for x in ["volume", "sound", "mute"]):
        candidates[Intent.SYSTEM_CONTROL] = candidates.get(Intent.SYSTEM_CONTROL, 0) + 3
    if any(x in normalized for x in ["brightness", "screen", "display"]):
        candidates[Intent.SYSTEM_CONTROL] = candidates.get(Intent.SYSTEM_CONTROL, 0) + 3
    if any(x in normalized for x in ["cpu", "ram", "memory", "battery"]):
        candidates[Intent.SYSTEM_QUERY] = candidates.get(Intent.SYSTEM_QUERY, 0) + 4 # Strong match

    # Process Keywords
    if "process" in normalized or "task" in normalized:
        candidates[Intent.PROCESS_CONTROL] = candidates.get(Intent.PROCESS_CONTROL, 0) + 3

    # Browser Keywords
    if any(x in normalized for x in ["tab", "history", "download"]):
        candidates[Intent.BROWSER_CONTROL] = candidates.get(Intent.BROWSER_CONTROL, 0) + 3

    # Media Keywords
    if any(x in normalized for x in ["play", "pause", "next", "previous", "song", "music"]):
        candidates[Intent.MEDIA_CONTROL] = candidates.get(Intent.MEDIA_CONTROL, 0) + 4

    # 3. Select Best Intent
    if not candidates:
        detected_intent = Intent.UNKNOWN
        confidence = 0.0
    else:
        detected_intent = max(candidates, key=candidates.get)
        raw_score = candidates[detected_intent]
        
        # Normalize score to 0.0 - 1.0
        # Assume max possible score is around 8-10
        confidence = min(raw_score / 8.0, 1.0)

    # 4. Refinement / Conflict Resolution
    if detected_intent == Intent.OPEN_APP and "search" in normalized:
        detected_intent = Intent.SEARCH_WEB
        confidence = 0.9
        
    if detected_intent == Intent.CLOSE_APP:
         if "process" in normalized or "task" in normalized:
             detected_intent = Intent.PROCESS_CONTROL
    
    # Construct Result
    target = None
    if websites: target = list(websites)[0]
    elif apps: target = list(apps)[0]
    
    # Special Handling: Search Query
    if detected_intent == Intent.SEARCH_WEB:
        query = normalized.replace("search", "").replace(" for ", " ").replace("please", "").strip()
        if query: target = query
        elif not target: confidence -= 0.2

    # Special Handling: Process Target
    if detected_intent == Intent.PROCESS_CONTROL and not target:
        parts = normalized.split()
        if len(parts) > 1: target = parts[-1]

    return NLUResult(
        original_text=doc.text,
        normalized_text=normalized,
        intent=detected_intent,
        action=best_action,
        target=target,
        confidence=confidence,
        parameters={"number": number}
    )

# ==================================================================================
# LAYER 7: BEST GUESS RESOLVER
# ==================================================================================

def best_guess(result: NLUResult) -> NLUResult:
    """
    Layer 7: Fallback if confidence is low or UNKNOWN.
    Infer from context/emotion.
    """
    if result.intent != Intent.UNKNOWN:
        return result
        
    text = result.normalized_text
    
    # Implicit patterns
    if "too loud" in text:
        result.intent = Intent.SYSTEM_CONTROL
        result.action = "decrease"
        result.parameters["target_system"] = "volume"
        result.guess_explanation = "Inferred volume control from 'too loud'"
        
    elif "too dark" in text or "cant see" in text:
        result.intent = Intent.SYSTEM_CONTROL
        result.action = "increase"
        result.parameters["target_system"] = "brightness"
        result.guess_explanation = "Inferred brightness control from context"
        
    elif "bored" in text:
        result.intent = Intent.SEARCH_WEB
        result.target = "youtube"
        result.action = "open"
        result.guess_explanation = "Inferred desire for entertainment"

    return result

# ==================================================================================
# PUBLIC API
# ==================================================================================

def process_command(text: str) -> NLUResult:
    """
    Main Pipeline Entry Point.
    Returns structured NLUResult.
    """
    # 1. Normalize
    norm = normalize_text(text)
    
    # 2. Analyze (spaCy)
    doc = analyze_text(norm)
    
    # 6. Score
    result = score_intent(norm, doc)
    
    # 7. Best Guess
    final_result = best_guess(result)
    
    return final_result
