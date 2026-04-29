"""
Eva AI - Camb.ai Translation API Provider
"""

import logging
import requests

logger = logging.getLogger("eva.api.camb_ai")

CAMB_API_URL = "https://client.camb.ai/apis/end_to_end_dubbing"


class CambAPI:
    def __init__(self, api_key):
        self.api_key = api_key

    def translate(self, text, target_language):
        """Translate text using Camb.ai."""
        try:
            headers = {
                "x-api-key": self.api_key,
                "Content-Type": "application/json",
            }
            data = {
                "text": text,
                "target_language": target_language,
            }
            resp = requests.post(CAMB_API_URL, json=data, headers=headers, timeout=30)
            resp.raise_for_status()
            result = resp.json()
            return result.get("translated_text", result.get("text", ""))
        except Exception as e:
            logger.error(f"Camb.ai API error: {e}")
            return None

    def query(self, prompt, max_tokens=512, temperature=0.7):
        """Camb.ai is translation-only; redirect to translate."""
        if "translate" in prompt.lower():
            parts = prompt.split("translate", 1)
            if len(parts) > 1:
                return self.translate(parts[1].strip(), "en")
        return None
