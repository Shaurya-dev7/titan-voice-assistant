"""
Titan Voice Assistant - Main Application
========================================

The core deterministic, offline voice assistant.
Integrates:
- Speech Recognition (Wake word & Command)
- NLU Engine (spaCy + rapidfuzz)
- Execution Engine (Undo + Actions)
- TTS Output
"""

import sys
import os
import time
# import speech_recognition as sr # Removed for Vosk
import pyttsx3
import nlu_engine
from execution_engine import Executor
from vosk_engine import VoskEngine
import context_engine
from context_engine import ContextEngine, ClarificationType

# ==================================================================================
# CONFIGURATION
# ==================================================================================

WAKE_WORD = "hey titan"
WAKE_WORD = "hey titan"
WAKE_WORD_VARIATIONS = [
    "hey titan", "titan", "tytan", "tighten", "a titan",
    "dayton", "titans"
]

# Initialize Core Components
# recognizer = sr.Recognizer() # Removed
speech_engine = VoskEngine()
executor = Executor()
ctx_engine = ContextEngine()
engine = None 

# ==================================================================================
# TTS ENGINE
# ==================================================================================

def speak(text: str):
    """Output speech to user."""
    print(f"[TITAN]: {text}")
    global engine
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        # Try to find a female voice
        for v in voices:
            if "zira" in v.name.lower():
                engine.setProperty('voice', v.id)
                break
        engine.setProperty('rate', 175)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
        del engine
    except Exception as e:
        print(f"TTS Error: {e}")

# ==================================================================================
# SPEECH INPUT
# ==================================================================================

def listen(timeout=5, phrase_limit=None) -> str:
    """Listen to microphone using Vosk."""
    return speech_engine.listen(timeout, phrase_limit)

# ==================================================================================
# MAIN LOOP
# ==================================================================================

def verify_wake_word(text: str) -> bool:
    if not text: return False
    # Simple check for now, can be improved with fuzzy
    for v in WAKE_WORD_VARIATIONS:
        if v in text:
            return True
    return False

def main():
    print("====================================")
    print("   TITAN VOICE ASSISTANT ONLINE     ")
    print("   (Offline Mode: Vosk)             ")
    print("====================================")
    
    speak("Titan is online and ready.")
    
    # State for conversation loop
    is_active_session = False
    last_interaction_time = 0
    SESSION_TIMEOUT = 15 
    
    while True:
        try:
            # 1. Determine Listening Mode
            text = ""
            if is_active_session and (time.time() - last_interaction_time < SESSION_TIMEOUT):
                print(f"[Active Session] Listening... ({int(SESSION_TIMEOUT - (time.time() - last_interaction_time))}s left)")
                text = listen(timeout=5)
                if not text:
                    continue
                command_text = text
            else:
                # Timed out
                if is_active_session:
                    print("[Session Timed Out] Waiting for wake word...")
                    is_active_session = False
                
                # Wake Word logic
                # Vosk stream is continuous, so we get chunks of text.
                # If text contains wake word, we extract command from it or listen next.
                text = listen() # Blocking listen until silence/text
                if not verify_wake_word(text):
                    continue
                
                speak("Yes?")
                command_text = listen(timeout=5)
                if not command_text:
                    continue

            # 2. Process Command (NLU)
            start_time = time.time()
            nlu_result = nlu_engine.process_command(command_text)

            
            # 3. Context Resolution
            resolved_result, confidence = ctx_engine.resolve(nlu_result)
            
            nlp_time = (time.time() - start_time) * 1000
            print(f"[DEBUG] Processing Time: {nlp_time:.2f}ms")
            print(f"[DEBUG] Intent: {resolved_result.intent} | Confidence: {confidence}")
            
            # 4. Clarification / Confidence Check
            if confidence < 0.6:
                # Low confidence logic
                if resolved_result.intent == nlu_engine.Intent.CLOSE_APP and not resolved_result.target:
                    speak("Which app should I close?")
                    ctx_engine.set_clarification(ClarificationType.AMBIGUOUS_TARGET, resolved_result.intent, [])
                    # Keep session and wait for answer
                    is_active_session = True
                    last_interaction_time = time.time()
                else:
                    speak("I'm not sure what you mean.")
                    # Don't keep session active for pure garbage/noise to avoid loop
                    # But if it was a genuine attempt, maybe we should.
                    # Let's keep it active to allow "I said..."
                    is_active_session = True
                    last_interaction_time = time.time()
                continue
            
                continue
            
            # 5. Planning (Execution 2.0)
            plan = executor.plan(resolved_result)
            
            # 6. Instant Feedback Loop
            # Speak BEFORE executing heavy tasks
            if plan.feedback_text:
                speak(plan.feedback_text)
            
            # 7. Execute Async-ish
            # In a real async loop we'd await, but here we just call it.
            # Since TTS is async/queued, this runs while TTS might be finishing.
            result_output = plan.execute()
            
            # 8. Update Context
            execution_success = "error" not in str(result_output).lower()
            ctx_engine.update(resolved_result, execution_success)
            
            # If the execution returned a value (like system status), allow speaking it 
            # ONLY if it's different from the initial feedback
            if result_output and result_output != str(plan.feedback_text) and result_output != "None":
                 # Use a lighter print or delayed speak if needed
                 # For system status query, we WANT to hear the result.
                 if resolved_result.intent == nlu_engine.Intent.SYSTEM_QUERY:
                     speak(str(result_output))
                 else:
                     print(f"[Result]: {result_output}")
            
            # 9. Extend Session
            is_active_session = True
            last_interaction_time = time.time()
                    
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Critical Loop Error: {e}")
            is_active_session = False # Reset on error
            
if __name__ == "__main__":
    main()