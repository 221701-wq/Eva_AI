"""
Eva AI - Browser Automation Plugin
Browse the web like a human using Selenium.
"""

import logging
import time
import sys
from pathlib import Path

logger = logging.getLogger("eva.plugins.browser")


class BrowserPlugin:
    """Automates web browsing using Selenium + ChromeDriver."""

    def __init__(self):
        self._driver = None
        self._available = False
        self._check_availability()

    def _check_availability(self):
        try:
            import selenium
            self._available = True
        except ImportError:
            logger.info("Selenium not installed. Browser automation disabled.")
            logger.info("To enable: pip install selenium webdriver-manager")

    def _ensure_driver(self):
        if self._driver:
            return True
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.chrome.options import Options

            options = Options()
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")

            try:
                from webdriver_manager.chrome import ChromeDriverManager
                service = Service(ChromeDriverManager().install())
                self._driver = webdriver.Chrome(service=service, options=options)
            except Exception:
                self._driver = webdriver.Chrome(options=options)

            self._driver.set_window_size(1280, 800)
            logger.info("Chrome browser initialized.")
            return True
        except Exception as e:
            logger.error(f"Browser init failed: {e}")
            logger.info("Make sure Google Chrome is installed.")
            return False

    def search(self, query):
        """Search the web using Google."""
        if not self._ensure_driver():
            return f"Browser not available. Search manually: https://www.google.com/search?q={query.replace(' ', '+')}"
        try:
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            self._driver.get(url)
            time.sleep(2)

            from selenium.webdriver.common.by import By
            results = []
            elements = self._driver.find_elements(By.CSS_SELECTOR, "div.g")
            for elem in elements[:5]:
                try:
                    title_el = elem.find_element(By.CSS_SELECTOR, "h3")
                    link_el = elem.find_element(By.CSS_SELECTOR, "a")
                    title = title_el.text
                    link = link_el.get_attribute("href")
                    if title and link:
                        results.append(f"- {title}\n  {link}")
                except Exception:
                    continue

            if results:
                return f"Search results for '{query}':\n" + "\n".join(results)
            return f"Search completed. Opened: {url}"
        except Exception as e:
            logger.error(f"Search error: {e}")
            return f"Search failed: {e}"

    def open_url(self, url):
        """Navigate to a URL."""
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        if not self._ensure_driver():
            return f"Browser not available. Open manually: {url}"
        try:
            self._driver.get(url)
            time.sleep(2)
            title = self._driver.title
            return f"Opened: {title} ({url})"
        except Exception as e:
            return f"Failed to open {url}: {e}"

    def get_page_text(self, max_chars=2000):
        """Get text content of current page."""
        if not self._driver:
            return "No browser session active."
        try:
            from selenium.webdriver.common.by import By
            body = self._driver.find_element(By.TAG_NAME, "body")
            text = body.text[:max_chars]
            return text
        except Exception as e:
            return f"Failed to get page text: {e}"

    def screenshot(self, filepath=None):
        """Take a screenshot of the current page."""
        if not self._driver:
            return None
        try:
            if filepath is None:
                filepath = str(Path(__file__).parent.parent / "data" / "screenshot.png")
            self._driver.save_screenshot(filepath)
            return filepath
        except Exception as e:
            logger.error(f"Screenshot failed: {e}")
            return None

    def close(self):
        if self._driver:
            try:
                self._driver.quit()
            except Exception:
                pass
            self._driver = None

    @property
    def available(self):
        return self._available
