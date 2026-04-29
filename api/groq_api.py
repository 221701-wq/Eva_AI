"""
Eva AI - Groq API Provider
Fast inference using Groq's LPU.
"""

import logging
import requests

logger = logging.getLogger("eva.api.groq")

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.3-70b-versatile"


class GroqAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.model = DEFAULT_MODEL

    def query(self, prompt, max_tokens=512, temperature=0.7):
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            data = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "You are Eva, a helpful AI assistant."},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            resp = requests.post(GROQ_API_URL, json=data, headers=headers, timeout=30)
            resp.raise_for_status()
            result = resp.json()
            return result["choices"][0]["message"]["content"].strip()
        except requests.exceptions.HTTPError as e:
            if e.response and e.response.status_code == 429:
                logger.warning("Groq rate limit reached.")
            else:
                logger.error(f"Groq API error: {e}")
            return None
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            return None
