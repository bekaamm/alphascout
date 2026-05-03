"""Jina Reader wrapper — clean text extraction from any URL."""

from __future__ import annotations

import logging

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

log = logging.getLogger("alphascout.reader")

JINA_READER = "https://r.jina.ai"


class JinaReader:
    def __init__(self, api_key: str | None = None, timeout: float = 30.0):
        # api_key is optional — the public endpoint works without auth at low rate,
        # but a key gives much higher quota and faster responses.
        self.api_key = api_key
        self.timeout = timeout

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=5), reraise=True)
    def read(self, url: str, return_format: str = "markdown") -> str:
        """Fetch the page through Jina Reader and return clean markdown/text."""
        headers = {"X-Return-Format": return_format}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        target = f"{JINA_READER}/{url}"
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as c:
                r = c.get(target, headers=headers)
                r.raise_for_status()
                return r.text
        except Exception as e:
            log.warning("jina reader failed for %s: %s", url, e)
            raise

    def safe_read(self, url: str, max_chars: int = 8000) -> str:
        """Best-effort read; returns "" on failure rather than raising."""
        try:
            text = self.read(url)
        except Exception:
            return ""
        return text[:max_chars]
