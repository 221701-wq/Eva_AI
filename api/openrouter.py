"""
Eva AI - OpenRouter API Provider
"""

import logging
import requests

logger = logging.getLogger("eva.api.openrouter")

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "meta-llama/llama-3.1-8b-instruct:free"


class OpenRouterAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.model = DEFAULT_MODEL

    def query(self, prompt, max_tokens=512, temperature=0.7):
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/Eva-AI",
                "X-Title": "Eva AI Assistant",
            }
            data = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            resp = requests.post(OPENROUTER_URL, json=data, headers=headers, timeout=30)
            resp.raise_for_status()
            result = resp.json()
            return result["choices"][0]["message"]["content"].strip()
        except requests.exceptions.HTTPError as e:
            if e.response and e.response.status_code == 429:
                logger.warning("OpenRouter rate limit reached.")
            else:
                logger.error(f"OpenRouter API error: {e}")
            return None
        except Exception as e:
            logger.error(f"OpenRouter API error: {e}")
            return None
