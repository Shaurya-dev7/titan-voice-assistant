"""
Vosk Engine - Offline Speech Recognition
========================================
Wrapper for Vosk API to provide fast, offline STT.
"""

import os
import sys
import queue
import json
import sounddevice as sd
from vosk import Model, KaldiRecognizer

# Configurations
MODEL_PATH = "model"
SAMPLERATE = 16000
BLOCKSIZE = 8000
AUDIO_QUEUE = queue.Queue()

class VoskEngine:
    def __init__(self):
        if not os.path.exists(MODEL_PATH):
            print(f"[VOSK ERROR] Model not found at '{MODEL_PATH}'. Run setup_vosk.py first.")
            self.model = None
            self.rec = None
        else:
            print("[VOSK] Loading Model... (This may take a few seconds)")
            self.model = Model(MODEL_PATH)
            self.rec = KaldiRecognizer(self.model, SAMPLERATE)
            print("[VOSK] Model Loaded.")

    def _audio_callback(self, indata, frames, time, status):
        """Callback for sounddevice."""
        if status:
            print(status, file=sys.stderr)
        AUDIO_QUEUE.put(bytes(indata))

    def listen(self, timeout=None, phrase_limit=None):
        """
        Listen for speech and return text.
        Equivalent to speech_recognition's listen but offline.
        """
        if not self.model:
            return ""

        print("[VOSK] Listening...")
        
        # Clear queue
        with AUDIO_QUEUE.mutex:
            AUDIO_QUEUE.queue.clear()
            
        text_result = ""
        
        try:
            with sd.RawInputStream(samplerate=SAMPLERATE, blocksize=BLOCKSIZE, dtype='int16',
                                   channels=1, callback=self._audio_callback):
                
                # Simple timeout mechanism
                import time
                start_time = time.time()
                
                while True:
                    # Check timeout
                    if timeout and (time.time() - start_time > timeout):
                        return ""
                        
                    data = AUDIO_QUEUE.get()
                    if self.rec.AcceptWaveform(data):
                        res = json.loads(self.rec.Result())
                        if res.get("text"):
                            text_result = res["text"]
                            print(f"[VOSK Heard]: {text_result}")
                            return text_result
                    else:
                        # Partial result
                        # partial = json.loads(self.rec.PartialResult())
                        # print(partial)
                        pass
                        
        except Exception as e:
            print(f"[VOSK ERROR]: {e}")
            return ""
            
        return ""

if __name__ == "__main__":
    v = VoskEngine()
    print(v.listen(10))
