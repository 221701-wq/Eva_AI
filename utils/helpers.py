"""
Eva AI - Utility helpers
"""

import os
import sys
import logging
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent.parent.resolve()
LOGS_DIR = BASE_DIR / "logs"


def setup_logging(level="INFO"):
    """Configure logging for Eva."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"eva_{datetime.now():%Y%m%d}.log"

    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    logging.getLogger("faster_whisper").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    return logging.getLogger("eva")


def is_windows():
    return sys.platform.startswith("win")


def safe_path(path_str):
    """Convert a path string to OS-appropriate Path object."""
    return Path(path_str).resolve()


def timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def truncate(text, max_len=200):
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
