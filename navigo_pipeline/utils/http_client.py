"""Polite HTTP client with robots.txt enforcement, rate limiting, and retries."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests


@dataclass
class FetchResult:
    """Result returned by PoliteHttpClient.get()."""

    url: str
    status_code: int
    text: str
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        """Return True if fetch succeeded with HTTP 2xx."""
        return self.error is None and 200 <= self.status_code < 300


class PoliteHttpClient:
    """HTTP client that honors robots.txt, rate limits per host, and retries cleanly."""

    def __init__(
        self,
        user_agent: str,
        timeout_seconds: int = 20,
        min_delay_seconds: float = 1.5,
        max_retries: int = 2,
        respect_robots_txt: bool = True,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds
        self.min_delay_seconds = min_delay_seconds
        self.max_retries = max_retries
        self.respect_robots_txt = respect_robots_txt
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})
        self._last_request_by_host: dict[str, float] = {}
        self._robots_cache: dict[str, Optional[RobotFileParser]] = {}

    def can_fetch(self, url: str) -> bool:
        """Check host's robots.txt policy for the configured user agent."""
        if not self.respect_robots_txt:
            return True

        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots_cache:
            rp = RobotFileParser()
            robots_url = f"{origin}/robots.txt"
            try:
                resp = self.session.get(robots_url, timeout=10)
                if resp.status_code == 200:
                    rp.parse(resp.text.splitlines())
                    self._robots_cache[origin] = rp
                else:
                    # Missing robots.txt defaults to allowed, while explicit errors stay safe.
                    self._robots_cache[origin] = None
            except requests.RequestException:
                self._robots_cache[origin] = None

        cached = self._robots_cache[origin]
        if cached is None:
            return True
        return cached.can_fetch(self.user_agent, url)

    def _wait_for_rate_limit(self, host: str) -> None:
        """Enforce minimum delay between consecutive requests to the same host."""
        last_ts = self._last_request_by_host.get(host)
        if last_ts is not None:
            elapsed = time.monotonic() - last_ts
            if elapsed < self.min_delay_seconds:
                time.sleep(self.min_delay_seconds - elapsed)
        self._last_request_by_host[host] = time.monotonic()

    def get(self, url: str) -> FetchResult:
        """Fetch a URL politely after checking robots.txt and rate limits."""
        if not self.can_fetch(url):
            return FetchResult(url=url, status_code=403, text="", error="Blocked by robots.txt")

        host = urlparse(url).netloc
        last_error = None
        for attempt in range(self.max_retries + 1):
            self._wait_for_rate_limit(host)
            try:
                resp = self.session.get(url, timeout=self.timeout_seconds)
                if resp.status_code >= 500 and attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                return FetchResult(url=resp.url or url, status_code=resp.status_code, text=resp.text)
            except requests.RequestException as exc:
                last_error = str(exc)
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))

        return FetchResult(url=url, status_code=0, text="", error=last_error or "Unknown request error")
