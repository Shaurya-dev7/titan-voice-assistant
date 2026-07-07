"""
Context Engine - Advanced Session Memory for Titan
==================================================

Handles:
1. Session State (Safe, Ephemeral, Restricted)
2. Context Resolution (Anaphora, Implicit Targets)
3. Clarification State Machine
4. Safety Guards & Confidence Scoring
"""

import time
import dataclasses
from enum import Enum
from typing import Optional, Dict, List, Any, Tuple
from nlu_engine import NLUResult, Intent

# ==================================================================================
# CONSTANTS & CONFIG
# ==================================================================================

CONTEXT_EXPIRY_SECONDS = 300  # 5 minutes for ephemeral context
CLARIFICATION_EXPIRY_SECONDS = 60 # 1 minute to answer clarification

class ContextPriority(Enum):
    SAFE = "safe"           # Volume, Brightness (Persists longer)
    EPHEMERAL = "ephemeral" # Intents, Targets (Expires quickly)
    RESTRICTED = "restricted" # Admin (Never persisted/inferred)

class ClarificationType(Enum):
    NONE = "none"
    AMBIGUOUS_TARGET = "ambiguous_target"
    CONFIRMATION = "confirmation"

@dataclasses.dataclass
class ClarificationState:
    type: ClarificationType = ClarificationType.NONE
    origin_intent: Optional[Intent] = None
    options: List[str] = dataclasses.field(default_factory=list)
    timestamp: float = 0.0

@dataclasses.dataclass
class TitanContext:
    # Safe State (Persisted until reset/restart)
    volume_level: Optional[int] = None
    brightness_level: Optional[int] = None
    last_media_action: Optional[str] = None
    
    # Ephemeral State (Expires)
    last_intent: Optional[Intent] = None
    last_target: Optional[str] = None
    last_action: Optional[str] = None
    last_timestamp: float = 0.0
    
    # Clarification State
    clarification: ClarificationState = dataclasses.field(default_factory=ClarificationState)

# ==================================================================================
# CONTEXT ENGINE
# ==================================================================================

class ContextEngine:
    def __init__(self):
        self.state = TitanContext()
        self.locked = False # For multi-step (not fully utilized in single-thread but good practice)

    def resolve(self, nlu_result: NLUResult) -> Tuple[NLUResult, float]:
        """
        Enrich NLU result with context.
        Returns: (Resolved NLUResult, Confidence Score 0.0-1.0)
        """
        # 0. Check Expiration
        self._check_expiration()
        
        # 1. Handle Explicit Reset
        if "reset context" in nlu_result.normalized_text or "forget that" in nlu_result.normalized_text:
            self.reset()
            # Return special "done" result? Or just handle in main?
            # Let's map it to an internal intent handling or just safe return
            nlu_result.intent = Intent.UNKNOWN # Executor will say "I don't know" - maybe better to have explicit Intent.RESET
            return nlu_result, 1.0

        # 2. Handle Clarification Response
        if self.state.clarification.type != ClarificationType.NONE:
            # Check if text matches option
            # This logic needs to be robust (fuzzy match against options)
            # For now, simple pass-through to let logic proceed if not answering
            pass

        # 3. Handle Anaphora / "It" / "That" / "The Same"
        if self._needs_resolution(nlu_result):
            resolved, conf = self._apply_resolution(nlu_result)
            return resolved, conf
            
        # 4. Handle Implicit Targets (e.g., "Volume Up" -> inferred from last implicit)
        # NLU Engine already does some best-guess, but Context can supersede based on history
        
        return nlu_result, nlu_result.confidence

    def _needs_resolution(self, result: NLUResult) -> bool:
        """Check if command uses references like 'it', 'that' or missing target."""
        text = result.normalized_text
        refs = {"it", "that", "this", "same", "again"}
        has_ref = any(r in text.split() for r in refs)
        
        # Missing target for actions that need one
        needs_target = result.intent in [Intent.OPEN_APP, Intent.CLOSE_APP, Intent.SEARCH_WEB]
        missing_target = needs_target and not result.target
        
        return has_ref or missing_target

    def _apply_resolution(self, result: NLUResult) -> Tuple[NLUResult, float]:
        """Resolve ambiguous target from history."""
        # Safety Guard: Don't guess for Close if context empty
        if result.intent == Intent.CLOSE_APP:
            if not self.state.last_target:
                # UNRESOLVABLE
                result.parameters["missing_target"] = True
                return result, 0.2 # Low confidence -> clarification
            
            # Resolve to last target
            result.target = self.state.last_target
            return result, 0.9

        # General Resolution
        if self.state.last_target:
             # "Open it" -> Open [Last Target]
             if not result.target:
                 result.target = self.state.last_target
                 return result, 0.8
        
        # If still no target and needed
        if result.intent in [Intent.OPEN_APP, Intent.SEARCH_WEB] and not result.target:
             return result, 0.3 # Low confidence

        return result, result.confidence

    def update(self, result: NLUResult, execution_success: bool):
        """Update context after execution."""
        if not execution_success:
            return # 7. Failure Rollback (simply don't update)
            
        timestamp = time.time()
        
        # Update Ephemeral
        if result.intent not in [Intent.UNKNOWN, Intent.ADMIN_COMMAND, Intent.SYSTEM_CONTROL]:
            # Don't update "last target" for volume commands
            self.state.last_intent = result.intent
            if result.target:
                self.state.last_target = result.target
            self.state.last_action = result.action
            self.state.last_timestamp = timestamp
        
        # Update Safe State
        if result.intent == Intent.SYSTEM_CONTROL:
             # Just timestamp update? Or track values?
             # Tracking values requires bi-directional sync with Executor which reports back new values.
             # For now, just reset timestamp to keep session alive? 
             # Actually, safe state persists regardless.
             pass
             
        # Clear Clarification
        self.state.clarification = ClarificationState()

    def _check_expiration(self):
        """Expire ephemeral context."""
        if time.time() - self.state.last_timestamp > CONTEXT_EXPIRY_SECONDS:
            self.state.last_intent = None
            self.state.last_target = None
            self.state.last_action = None
            # Keep Safe State (Volume/Brightness)
            
        if time.time() - self.state.clarification.timestamp > CLARIFICATION_EXPIRY_SECONDS:
            self.state.clarification = ClarificationState()

    def set_clarification(self, type: ClarificationType, intent: Intent, options: List[str]):
        """Enter clarification state."""
        self.state.clarification = ClarificationState(
            type=type,
            origin_intent=intent,
            options=options,
            timestamp=time.time()
        )

    def reset(self):
        """Explicit reset."""
        self.state = TitanContext()
