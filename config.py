"""
Eva AI - Configuration Management
Handles API keys, settings, and runtime configuration.
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime, date

BASE_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = BASE_DIR / "config.json"
USAGE_FILE = BASE_DIR / "data" / "api_usage.json"

DEFAULT_CONFIG = {
    "wake_word": "eva",
    "wake_word_sensitivity": 0.6,
    "voice_speed": 175,
    "voice_volume": 0.9,
    "command_wait_seconds": 3,
    "whisper_model": "tiny",
    "local_llm_model": "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf",
    "use_local_llm": True,
    "api_keys": {
        "huggingface": "",
        "nvidia_nim": "",
        "openrouter": "",
        "groq": "",
        "camb_ai": ""
    },
    "api_daily_limits": {
        "huggingface": 1000,
        "nvidia_nim": 500,
        "openrouter": 200,
        "groq": 1000,
        "camb_ai": 100
    },
    "api_priority": [
        "local",
        "groq",
        "huggingface",
        "nvidia_nim",
        "openrouter"
    ],
    "browser": "chrome",
    "text_input_enabled": True,
    "tts_enabled": True,
    "stt_enabled": True,
    "log_level": "INFO",
    "max_conversation_history": 50,
    "auto_upgrade": True
}


class Config:
    """Manages Eva's configuration and API key tracking."""

    def __init__(self):
        self._config = {}
        self._usage = {}
        self._load()

    def _load(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r") as f:
                    self._config = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._config = {}

        for key, value in DEFAULT_CONFIG.items():
            if key not in self._config:
                self._config[key] = value
            elif isinstance(value, dict):
                for k, v in value.items():
                    if k not in self._config[key]:
                        self._config[key][k] = v

        self._load_usage()
        self.save()

    def _load_usage(self):
        if USAGE_FILE.exists():
            try:
                with open(USAGE_FILE, "r") as f:
                    self._usage = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._usage = {}
        today = date.today().isoformat()
        if self._usage.get("date") != today:
            self._usage = {"date": today, "calls": {}}

    def _save_usage(self):
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(USAGE_FILE, "w") as f:
            json.dump(self._usage, f, indent=2)

    def save(self):
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, "w") as f:
            json.dump(self._config, f, indent=2)

    def get(self, key, default=None):
        keys = key.split(".")
        val = self._config
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k)
            else:
                return default
            if val is None:
                return default
        return val

    def set(self, key, value):
        keys = key.split(".")
        cfg = self._config
        for k in keys[:-1]:
            if k not in cfg or not isinstance(cfg[k], dict):
                cfg[k] = {}
            cfg = cfg[k]
        cfg[keys[-1]] = value
        self.save()

    def get_api_key(self, provider):
        return self.get(f"api_keys.{provider}", "")

    def set_api_key(self, provider, key):
        self.set(f"api_keys.{provider}", key)

    def track_api_call(self, provider):
        today = date.today().isoformat()
        if self._usage.get("date") != today:
            self._usage = {"date": today, "calls": {}}
        calls = self._usage["calls"]
        calls[provider] = calls.get(provider, 0) + 1
        self._save_usage()

    def get_api_calls_today(self, provider):
        today = date.today().isoformat()
        if self._usage.get("date") != today:
            return 0
        return self._usage.get("calls", {}).get(provider, 0)

    def is_api_available(self, provider):
        key = self.get_api_key(provider)
        if not key:
            return False
        limit = self.get(f"api_daily_limits.{provider}", 999999)
        used = self.get_api_calls_today(provider)
        return used < limit

    def get_best_api(self):
        priority = self.get("api_priority", ["local", "groq", "huggingface"])
        for provider in priority:
            if provider == "local":
                if self.get("use_local_llm", True):
                    return "local"
                continue
            if self.is_api_available(provider):
                return provider
        return None

    def get_api_status(self):
        status = {}
        for provider in self._config.get("api_keys", {}):
            key = self.get_api_key(provider)
            limit = self.get(f"api_daily_limits.{provider}", 999999)
            used = self.get_api_calls_today(provider)
            status[provider] = {
                "configured": bool(key),
                "used_today": used,
                "daily_limit": limit,
                "remaining": max(0, limit - used),
                "available": self.is_api_available(provider)
            }
        return status
