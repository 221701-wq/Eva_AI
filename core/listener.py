"""
Eva AI - Voice Command Listener
Records and transcribes user commands using faster-whisper.
"""

import logging
import time
import sys
import os
from pathlib import Path

logger = logging.getLogger("eva.listener")

SAMPLE_RATE = 16000
SILENCE_THRESHOLD = 0.015
SILENCE_DURATION = 1.5
MAX_RECORD_SECONDS = 15
MIN_RECORD_SECONDS = 0.5


class Listener:
    """Records audio and transcribes using faster-whisper."""

    def __init__(self, whisper_model_size="tiny"):
        self._model_size = whisper_model_size
        self._whisper = None
        self._available = False
        self._init_whisper()

    def _init_whisper(self):
        try:
            from faster_whisper import WhisperModel

            logger.info(f"Loading Whisper model ({self._model_size})...")
            logger.info("First run may take a moment to download the model (~150MB)...")

            cache_dir = str(Path(__file__).parent.parent / "models" / "whisper")
            os.makedirs(cache_dir, exist_ok=True)

            self._whisper = WhisperModel(
                self._model_size,
                device="cpu",
                compute_type="int8",
                download_root=cache_dir,
            )
            self._available = True
            logger.info("Whisper model loaded successfully.")
        except Exception as e:
            logger.error(f"Whisper init failed: {e}")
            logger.info("Voice input will be unavailable. Use text input instead.")
            logger.info("To fix: pip install faster-whisper")

    def listen(self, timeout=MAX_RECORD_SECONDS):
        """Record audio until silence detected, then transcribe."""
        if not self._available:
            return None

        try:
            import sounddevice as sd
            import numpy as np
        except ImportError:
            logger.error("sounddevice not installed.")
            return None

        logger.debug("Recording started...")
        frames = []
        silent_frames = 0
        required_silent = int(SILENCE_DURATION * SAMPLE_RATE / 1024)
        max_frames = int(timeout * SAMPLE_RATE / 1024)
        min_frames = int(MIN_RECORD_SECONDS * SAMPLE_RATE / 1024)

        try:
            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=1024,
            ) as stream:
                for _ in range(max_frames):
                    data, overflowed = stream.read(1024)
                    frames.append(data.copy())
                    energy = np.sqrt(np.mean(data ** 2))

                    if energy < SILENCE_THRESHOLD:
                        silent_frames += 1
                    else:
                        silent_frames = 0

                    if silent_frames >= required_silent and len(frames) > min_frames:
                        break
        except Exception as e:
            logger.error(f"Recording error: {e}")
            return None

        if len(frames) < min_frames:
            return None

        audio = np.concatenate(frames, axis=0).flatten()
        overall_energy = np.sqrt(np.mean(audio ** 2))
        if overall_energy < SILENCE_THRESHOLD * 0.5:
            return None

        return self._transcribe(audio)

    def _transcribe(self, audio):
        """Transcribe audio array using faster-whisper."""
        if not self._whisper:
            return None

        try:
            segments, info = self._whisper.transcribe(
                audio,
                language="en",
                beam_size=3,
                best_of=3,
                vad_filter=True,
            )
            text = " ".join(seg.text for seg in segments).strip()
            if text:
                logger.info(f"Transcribed: {text}")
            return text if text else None
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return None

    def transcribe_file(self, filepath):
        """Transcribe an audio file."""
        if not self._whisper:
            return None
        try:
            segments, _ = self._whisper.transcribe(str(filepath), language="en")
            return " ".join(seg.text for seg in segments).strip()
        except Exception as e:
            logger.error(f"File transcription error: {e}")
            return None

    @property
    def available(self):
        return self._available
