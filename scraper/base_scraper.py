import random
import time
import logging
from abc import ABC, abstractmethod
from typing import Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from fake_useragent import UserAgent

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import (
    DEFAULT_HEADERS, MAX_RETRIES, RETRY_WAIT,
    REQUEST_DELAY_MIN, REQUEST_DELAY_MAX
)

logger = logging.getLogger(__name__)

try:
    _ua = UserAgent()
    def random_ua():
        return _ua.random
except Exception:
    _USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    ]
    def random_ua():
        return random.choice(_USER_AGENTS)


class ScraperError(Exception):
    pass


class BaseScraper(ABC):

    def __init__(self):
        self.session = requests.Session()
        self._robots_cache: dict[str, RobotFileParser] = {}
        self.session.headers.update(DEFAULT_HEADERS)

    @abstractmethod
    def get_price(self, url: str) -> Optional[dict]:
        ...

    def fetch(self, url: str, **kwargs) -> requests.Response:
        self._rate_limit()
        headers = {**DEFAULT_HEADERS, "User-Agent": random_ua()}
        try:
            return self._fetch_with_retry(url, headers=headers, **kwargs)
        except Exception as exc:
            raise ScraperError(f"Fetch başarısız: {url} → {exc}") from exc

    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=RETRY_WAIT, max=30),
        retry=retry_if_exception_type((requests.RequestException,)),
        reraise=True,
    )
    def _fetch_with_retry(self, url: str, **kwargs) -> requests.Response:
        response = self.session.get(url, timeout=15, **kwargs)
        response.raise_for_status()
        return response

    def parse(self, html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "lxml")

    def _rate_limit(self):
        delay = random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
        logger.debug(f"Rate limit: {delay:.1f}s bekleniyor...")
        time.sleep(delay)

    def is_allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        base   = f"{parsed.scheme}://{parsed.netloc}"
        if base not in self._robots_cache:
            rp = RobotFileParser()
            rp.set_url(f"{base}/robots.txt")
            try:
                rp.read()
            except Exception:
                return True
            self._robots_cache[base] = rp
        return self._robots_cache[base].can_fetch("*", url)

    @staticmethod
    def clean_price(raw: str) -> Optional[float]:
        if not raw:
            return None
        cleaned = ""
        for ch in raw:
            if ch.isdigit() or ch in (".", ","):
                cleaned += ch
        if "," in cleaned and "." in cleaned:
            cleaned = cleaned.replace(".", "").replace(",", ".")
        elif "," in cleaned:
            cleaned = cleaned.replace(",", ".")
        try:
            return float(cleaned)
        except ValueError:
            return None
