"""
Eva AI - HuggingFace Inference API Provider
"""

import logging
import requests

logger = logging.getLogger("eva.api.huggingface")

HF_API_URL = "https://api-inference.huggingface.co/models/"
DEFAULT_MODEL = "mistralai/Mistral-7B-Instruct-v0.3"


class HuggingFaceAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.model = DEFAULT_MODEL

    def query(self, prompt, max_tokens=512, temperature=0.7):
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            data = {
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": max_tokens,
                    "temperature": temperature,
                    "return_full_text": False,
                },
            }
            url = f"{HF_API_URL}{self.model}"
            resp = requests.post(url, json=data, headers=headers, timeout=60)

            if resp.status_code == 503:
                logger.info("HuggingFace model loading, retrying...")
                import time
                time.sleep(10)
                resp = requests.post(url, json=data, headers=headers, timeout=60)

            resp.raise_for_status()
            result = resp.json()
            if isinstance(result, list) and result:
                return result[0].get("generated_text", "").strip()
            return None
        except requests.exceptions.HTTPError as e:
            if e.response and e.response.status_code == 429:
                logger.warning("HuggingFace rate limit reached.")
            else:
                logger.error(f"HuggingFace API error: {e}")
            return None
        except Exception as e:
            logger.error(f"HuggingFace API error: {e}")
            return None
