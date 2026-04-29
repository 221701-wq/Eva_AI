"""
Eva AI - Text-to-Speech Engine
Uses pyttsx3 (Windows SAPI5) for offline speech synthesis.
"""

import threading
import queue
import logging

logger = logging.getLogger("eva.speaker")


class Speaker:
    """Thread-safe TTS engine using pyttsx3."""

    def __init__(self, rate=175, volume=0.9):
        self._rate = rate
        self._volume = volume
        self._queue = queue.Queue()
        self._engine = None
        self._running = False
        self._thread = None
        self._enabled = True
        self._init_engine()

    def _init_engine(self):
        try:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", self._rate)
            self._engine.setProperty("volume", self._volume)
            voices = self._engine.getProperty("voices")
            for v in voices:
                if "female" in v.name.lower() or "zira" in v.name.lower():
                    self._engine.setProperty("voice", v.id)
                    break
            self._running = True
            self._thread = threading.Thread(target=self._worker, daemon=True)
            self._thread.start()
            logger.info("TTS engine initialized (pyttsx3)")
        except Exception as e:
            logger.warning(f"TTS init failed: {e}. Speech disabled.")
            self._engine = None
            self._enabled = False

    def _worker(self):
        while self._running:
            try:
                text = self._queue.get(timeout=1)
                if text is None:
                    break
                if self._engine and self._enabled:
                    self._engine.say(text)
                    self._engine.runAndWait()
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"TTS error: {e}")

    def speak(self, text):
        if not text:
            return
        if self._enabled and self._engine:
            self._queue.put(text)
        logger.debug(f"TTS: {text}")

    def speak_sync(self, text):
        if not text:
            return
        if self._enabled and self._engine:
            try:
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception as e:
                logger.error(f"TTS sync error: {e}")

    def set_rate(self, rate):
        self._rate = rate
        if self._engine:
            self._engine.setProperty("rate", rate)

    def set_volume(self, volume):
        self._volume = volume
        if self._engine:
            self._engine.setProperty("volume", volume)

    def toggle(self):
        self._enabled = not self._enabled
        return self._enabled

    @property
    def enabled(self):
        return self._enabled

    def stop(self):
        self._running = False
        self._queue.put(None)
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass
