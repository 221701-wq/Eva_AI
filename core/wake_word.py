"""
Eva AI - Wake Word Detection
Continuously listens for the wake word "Eva" using Vosk (offline).
Falls back to simple audio energy detection + whisper if Vosk unavailable.
"""

import json
import logging
import threading
import time
import sys
from pathlib import Path

logger = logging.getLogger("eva.wake_word")

SAMPLE_RATE = 16000
BLOCK_SIZE = 4000


class WakeWordDetector:
    """Detects the wake word 'Eva' using Vosk for lightweight offline recognition."""

    def __init__(self, wake_word="eva", sensitivity=0.6, model_path=None):
        self.wake_word = wake_word.lower()
        self.sensitivity = sensitivity
        self._running = False
        self._detected = threading.Event()
        self._thread = None
        self._recognizer = None
        self._audio_stream = None
        self._model = None
        self._use_vosk = False
        self._init_vosk(model_path)

    def _init_vosk(self, model_path=None):
        try:
            from vosk import Model, KaldiRecognizer
            import sounddevice as sd

            if model_path is None:
                from utils.model_downloader import ensure_model
                model_path = ensure_model("vosk")

            if model_path is None:
                logger.warning("Vosk model not available. Wake word detection will use fallback.")
                return

            logger.info(f"Loading Vosk model from {model_path}...")
            self._model = Model(model_path)
            self._recognizer = KaldiRecognizer(self._model, SAMPLE_RATE)
            self._recognizer.SetWords(True)
            self._use_vosk = True
            logger.info("Vosk wake word detector ready.")
        except ImportError as e:
            logger.warning(f"Vosk not available: {e}. Install with: pip install vosk")
        except Exception as e:
            logger.warning(f"Vosk init failed: {e}")

    def start(self):
        if self._running:
            return
        self._running = True
        self._detected.clear()
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._audio_stream:
            try:
                self._audio_stream.stop()
                self._audio_stream.close()
            except Exception:
                pass
            self._audio_stream = None

    def wait_for_wake_word(self, timeout=None):
        self._detected.clear()
        self.start()
        result = self._detected.wait(timeout=timeout)
        return result

    def _listen_loop(self):
        try:
            import sounddevice as sd
            import numpy as np
        except ImportError:
            logger.error("sounddevice not installed. Cannot listen for wake word.")
            return

        try:
            device_info = sd.query_devices(kind="input")
            logger.info(f"Using microphone: {device_info['name']}")
        except Exception as e:
            logger.error(f"No microphone found: {e}")
            logger.info("Wake word detection disabled. Use text input instead.")
            return

        if self._use_vosk:
            self._vosk_listen_loop(sd, np)
        else:
            self._energy_listen_loop(sd, np)

    def _vosk_listen_loop(self, sd, np):
        """Listen for wake word using Vosk recognizer."""
        from vosk import KaldiRecognizer

        recognizer = KaldiRecognizer(self._model, SAMPLE_RATE)
        recognizer.SetWords(True)

        def audio_callback(indata, frames, time_info, status):
            if status:
                logger.debug(f"Audio status: {status}")
            audio_bytes = (indata[:, 0] * 32767).astype(np.int16).tobytes()
            if recognizer.AcceptWaveform(audio_bytes):
                result = json.loads(recognizer.Result())
                text = result.get("text", "").lower()
                if self.wake_word in text:
                    logger.info(f"Wake word detected: '{text}'")
                    self._detected.set()
            else:
                partial = json.loads(recognizer.PartialResult())
                partial_text = partial.get("partial", "").lower()
                if self.wake_word in partial_text:
                    logger.info(f"Wake word detected (partial): '{partial_text}'")
                    self._detected.set()

        try:
            self._audio_stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK_SIZE,
                channels=1,
                dtype="float32",
                callback=audio_callback,
            )
            self._audio_stream.start()
            while self._running and not self._detected.is_set():
                time.sleep(0.1)
        except Exception as e:
            logger.error(f"Audio stream error: {e}")
        finally:
            if self._audio_stream:
                try:
                    self._audio_stream.stop()
                    self._audio_stream.close()
                except Exception:
                    pass

    def _energy_listen_loop(self, sd, np):
        """Fallback: detect speech by energy level, then use short whisper check."""
        ENERGY_THRESHOLD = 0.02
        CHECK_DURATION = 2

        while self._running and not self._detected.is_set():
            try:
                audio = sd.rec(
                    int(SAMPLE_RATE * CHECK_DURATION),
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                )
                sd.wait()
                energy = np.sqrt(np.mean(audio ** 2))
                if energy > ENERGY_THRESHOLD:
                    text = self._quick_transcribe(audio, np)
                    if text and self.wake_word in text.lower():
                        logger.info(f"Wake word detected (whisper): '{text}'")
                        self._detected.set()
            except Exception as e:
                logger.debug(f"Energy detection error: {e}")
                time.sleep(1)

    def _quick_transcribe(self, audio, np):
        """Quick transcription for wake word check."""
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel("tiny", device="cpu", compute_type="int8")
            audio_flat = audio.flatten()
            segments, _ = model.transcribe(audio_flat, language="en")
            text = " ".join(seg.text for seg in segments)
            return text.strip()
        except Exception as e:
            logger.debug(f"Quick transcribe failed: {e}")
            return ""

    @property
    def is_available(self):
        try:
            import sounddevice as sd
            sd.query_devices(kind="input")
            return True
        except Exception:
            return False
