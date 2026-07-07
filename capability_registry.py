"""
Capability Registry - Titan Safety & Permission System
======================================================

Defines what Titan CAN do and the safety requirements for each action.
"""

import dataclasses
from enum import Enum, auto
from typing import Dict, Optional

class SafetyLevel(Enum):
    SAFE = 1        # Information gathering (e.g., Get Time, Usage)
    LOW_RISK = 2    # Reversible UI actions (e.g., Volume, Open App)
    MEDIUM_RISK = 3 # Impactful but safe (e.g., Close App, Restart Service)
    HIGH_RISK = 4   # Potentially destructive (e.g., Kill Process, Delete File)
    CRITICAL = 5    # System critical (e.g., Shutdown, Format)

@dataclasses.dataclass
class Capability:
    name: str
    description: str
    safety_level: SafetyLevel
    requires_admin: bool
    reversible: bool

# Registry of all system capabilities
CAPABILITIES = {
    # --- LEVEL 1: SAFE ---
    "GET_SYSTEM_INFO": Capability(
        "Get System Info", "Read CPU/RAM/Battery stats", 
        SafetyLevel.SAFE, False, True
    ),
    "SEARCH_WEB": Capability(
        "Search Web", "Open a search query in browser",
        SafetyLevel.SAFE, False, True
    ),
    
    # --- LEVEL 2: LOW RISK ---
    "OPEN_APP": Capability(
        "Open Application", "Launch a program",
        SafetyLevel.LOW_RISK, False, True
    ),
    "SYSTEM_CONTROL_SAFE": Capability(
        "Safe System Control", "Volume/Brightness adjustments",
        SafetyLevel.LOW_RISK, False, True
    ),
    
    # --- LEVEL 3: MEDIUM RISK ---
    "CLOSE_APP": Capability(
        "Close Application", "Gracefully close a program",
        SafetyLevel.MEDIUM_RISK, False, False # Hard to reverse exactly state
    ),
    "LOCK_SCREEN": Capability(
        "Lock Screen", "Lock the workstation",
        SafetyLevel.MEDIUM_RISK, False, True # User can unlock
    ),
    
    # --- LEVEL 4: HIGH RISK ---
    "KILL_PROCESS": Capability(
        "Kill Process", "Force terminate a process",
        SafetyLevel.HIGH_RISK, True, False
    ),
    "DELETE_FILE": Capability(
        "Delete File", "Remove a file from disk",
        SafetyLevel.HIGH_RISK, False, False # Unless recycle bin
    ),
    
    # --- LEVEL 5: CRITICAL ---
    "SYSTEM_POWER": Capability(
        "System Power", "Shutdown/Restart/Sleep",
        SafetyLevel.CRITICAL, True, False
    ),
}

def get_capability(intent_name: str) -> Capability:
    """Map intent name to Capability."""
    # Mapping table
    MAPPING = {
        "open_app": "OPEN_APP",
        "close_app": "CLOSE_APP",
        "search_web": "SEARCH_WEB",
        "system_control": "SYSTEM_CONTROL_SAFE",
        "system_query": "GET_SYSTEM_INFO",
        "process_control": "KILL_PROCESS",
        "admin_command": "SYSTEM_POWER"
    }
    cap_key = MAPPING.get(intent_name)
    if cap_key and cap_key in CAPABILITIES:
        return CAPABILITIES[cap_key]
    
    # Default safe fallback
    return Capability("Unknown", "Unknown action", SafetyLevel.SAFE, False, True)
