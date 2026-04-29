"""
Eva AI - Smart API Manager
Routes requests to the best available API, tracks usage, handles rate limits.
Priority: local LLM > Groq > HuggingFace > NVIDIA NIM > OpenRouter
"""

import logging
import time
from pathlib import Path

logger = logging.getLogger("eva.api_manager")


class APIManager:
    """Manages all API providers with smart routing and rate limiting."""

    def __init__(self, config):
        self.config = config
        self._providers = {}
        self._local_llm = None
        self._init_providers()

    def _init_providers(self):
        """Initialize available API providers."""
        from api.groq_api import GroqAPI
        from api.huggingface import HuggingFaceAPI
        from api.nvidia_nim import NvidiaAPI
        from api.openrouter import OpenRouterAPI
        from api.camb_ai import CambAPI

        provider_classes = {
            "groq": GroqAPI,
            "huggingface": HuggingFaceAPI,
            "nvidia_nim": NvidiaAPI,
            "openrouter": OpenRouterAPI,
            "camb_ai": CambAPI,
        }

        for name, cls in provider_classes.items():
            key = self.config.get_api_key(name)
            if key:
                try:
                    self._providers[name] = cls(key)
                    logger.info(f"API provider '{name}' initialized.")
                except Exception as e:
                    logger.warning(f"Failed to init '{name}': {e}")

        if self.config.get("use_local_llm", True):
            self._init_local_llm()

    def _init_local_llm(self):
        """Initialize local LLM (TinyLlama via llama-cpp-python)."""
        try:
            from llama_cpp import Llama
            from utils.model_downloader import ensure_model

            model_path = ensure_model("tinyllama")
            if model_path:
                self._local_llm = Llama(
                    model_path=model_path,
                    n_ctx=2048,
                    n_threads=4,
                    verbose=False,
                )
                logger.info("Local LLM (TinyLlama) loaded.")
            else:
                logger.info("Local LLM model not available. Using cloud APIs.")
        except ImportError:
            logger.info("llama-cpp-python not installed. Local LLM disabled.")
            logger.info("To enable: pip install llama-cpp-python")
        except Exception as e:
            logger.warning(f"Local LLM init failed: {e}")

    def query(self, prompt, max_tokens=512, temperature=0.7, provider=None):
        """Send a query to the best available provider."""
        if provider and provider != "local":
            return self._query_provider(provider, prompt, max_tokens, temperature)

        if provider == "local" or self.config.get("use_local_llm", True):
            result = self._query_local(prompt, max_tokens, temperature)
            if result:
                return result

        priority = self.config.get("api_priority", ["groq", "huggingface", "nvidia_nim", "openrouter"])
        for name in priority:
            if name == "local":
                continue
            if self.config.is_api_available(name) and name in self._providers:
                result = self._query_provider(name, prompt, max_tokens, temperature)
                if result:
                    return result

        logger.warning("No API providers available for query.")
        return None

    def _query_local(self, prompt, max_tokens, temperature):
        """Query local LLM."""
        if not self._local_llm:
            return None
        try:
            response = self._local_llm(
                prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                stop=["User:", "\n\n"],
            )
            text = response["choices"][0]["text"].strip()
            logger.debug(f"Local LLM response: {text[:100]}")
            return text
        except Exception as e:
            logger.error(f"Local LLM query failed: {e}")
            return None

    def _query_provider(self, name, prompt, max_tokens, temperature):
        """Query a specific cloud provider."""
        provider = self._providers.get(name)
        if not provider:
            return None
        try:
            result = provider.query(prompt, max_tokens=max_tokens, temperature=temperature)
            if result:
                self.config.track_api_call(name)
            return result
        except Exception as e:
            logger.error(f"Provider '{name}' query failed: {e}")
            return None

    def translate(self, text, target_language):
        """Translate text using Camb.ai or fallback to general LLM."""
        if "camb_ai" in self._providers and self.config.is_api_available("camb_ai"):
            try:
                result = self._providers["camb_ai"].translate(text, target_language)
                if result:
                    self.config.track_api_call("camb_ai")
                    return result
            except Exception as e:
                logger.warning(f"Camb.ai translation failed: {e}")

        prompt = f"Translate the following text to {target_language}. Return only the translation.\nText: {text}\nTranslation:"
        return self.query(prompt, max_tokens=256)

    def generate_code(self, description, language="python"):
        """Generate code using the best available provider."""
        prompt = (
            f"Write {language} code for the following task. "
            f"Return only the code, no explanations.\n"
            f"Task: {description}\n"
            f"```{language}\n"
        )
        return self.query(prompt, max_tokens=1024, temperature=0.3)

    def chat(self, user_message, context=""):
        """Have a conversation."""
        prompt = (
            "You are Eva, a helpful AI assistant running on Windows. "
            "Be concise, friendly, and helpful.\n\n"
            f"{context}\n"
            f"User: {user_message}\n"
            "Eva:"
        )
        return self.query(prompt, max_tokens=256, temperature=0.7)

    def add_provider(self, name, api_key):
        """Add a new API provider at runtime."""
        self.config.set_api_key(name, api_key)

        provider_map = {
            "groq": "api.groq_api.GroqAPI",
            "huggingface": "api.huggingface.HuggingFaceAPI",
            "nvidia_nim": "api.nvidia_nim.NvidiaAPI",
            "openrouter": "api.openrouter.OpenRouterAPI",
            "camb_ai": "api.camb_ai.CambAPI",
        }

        if name in provider_map:
            module_path, class_name = provider_map[name].rsplit(".", 1)
            import importlib
            module = importlib.import_module(module_path)
            cls = getattr(module, class_name)
            self._providers[name] = cls(api_key)
            logger.info(f"Added API provider: {name}")
            return True
        return False

    def get_status(self):
        """Get status of all providers."""
        status = self.config.get_api_status()
        status["local"] = {
            "configured": self._local_llm is not None,
            "available": self._local_llm is not None,
            "used_today": 0,
            "daily_limit": "unlimited",
            "remaining": "unlimited",
        }
        return status
