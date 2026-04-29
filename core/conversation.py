"""
Eva AI - Conversation Memory
Maintains context and conversation history.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from collections import deque

logger = logging.getLogger("eva.conversation")

MEMORY_DIR = Path(__file__).parent.parent / "data" / "memory"


class Conversation:
    """Manages conversation history and context."""

    def __init__(self, max_history=50):
        self.max_history = max_history
        self._history = deque(maxlen=max_history)
        self._context = {}
        self._session_file = MEMORY_DIR / f"session_{datetime.now():%Y%m%d_%H%M%S}.json"
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        self._load_context()

    def add(self, role, content, metadata=None):
        entry = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        }
        if metadata:
            entry["metadata"] = metadata
        self._history.append(entry)
        self._auto_save()

    def add_user(self, text):
        self.add("user", text)

    def add_assistant(self, text, action=None):
        meta = {"action": action} if action else None
        self.add("assistant", text, metadata=meta)

    def add_system(self, text):
        self.add("system", text)

    def get_history(self, n=None):
        if n is None:
            return list(self._history)
        return list(self._history)[-n:]

    def get_context_prompt(self, n=10):
        """Get recent history formatted for LLM context."""
        recent = self.get_history(n)
        lines = []
        for entry in recent:
            role = entry["role"].capitalize()
            lines.append(f"{role}: {entry['content']}")
        return "\n".join(lines)

    def set_context(self, key, value):
        self._context[key] = value

    def get_context(self, key, default=None):
        return self._context.get(key, default)

    def clear(self):
        self._history.clear()
        self._context.clear()

    def _auto_save(self):
        try:
            data = {
                "history": list(self._history),
                "context": self._context,
            }
            with open(self._session_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        except Exception as e:
            logger.debug(f"Auto-save failed: {e}")

    def _load_context(self):
        """Load the most recent session for continuity."""
        try:
            sessions = sorted(MEMORY_DIR.glob("session_*.json"), reverse=True)
            if sessions:
                with open(sessions[0], "r", encoding="utf-8") as f:
                    data = json.load(f)
                old_history = data.get("history", [])
                for entry in old_history[-5:]:
                    self._history.append(entry)
                self._context = data.get("context", {})
                logger.debug("Loaded previous session context.")
        except Exception as e:
            logger.debug(f"Context load failed: {e}")

    def summary(self):
        """Get a brief summary of the current session."""
        total = len(self._history)
        user_msgs = sum(1 for e in self._history if e["role"] == "user")
        return f"{total} messages ({user_msgs} from user)"
