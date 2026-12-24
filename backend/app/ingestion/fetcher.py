"""Allowlisted, rate-limited, robots.txt & CAPTCHA-respecting HTTP fetcher."""

import hashlib
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, FrozenSet, Literal, Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.ingestion.manifest import DEFAULT_ALLOWED_DOMAINS, is_url_allowlisted

FetchStatus = Literal[
    "fetched",
    "blocked_allowlist",
    "blocked_robots",
    "blocked_captcha",
    "inaccessible",
]

CAPTCHA_MARKERS = (
    "g-recaptcha",
    "hcaptcha",
    "cf-turnstile",
    "verify you are human",
    "enter captcha",
    "captcha",
)


@dataclass(frozen=True)
class FetchResult:
    """Outcome of a safe HTTP fetch attempt."""

    url: str
    status: FetchStatus
    http_status: Optional[int] = None
    content_type: str = ""
    content_sha256: str = ""
    retrieved_at: Optional[datetime] = None
    raw_bytes: bytes = b""
    detail: Optional[str] = None


class SafeHttpFetcher:
    """HTTPX fetcher that enforces allowlist, robots.txt, rate limits, and CAPTCHA stop."""

    def __init__(
        self,
        *,
        allowed_domains: FrozenSet[str] = DEFAULT_ALLOWED_DOMAINS,
        user_agent: str = "JANSETU-AI-2.0-Bot/1.0 (+civic-research)",
        timeout_seconds: float = 15.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._allowed_domains = allowed_domains
        self._user_agent = user_agent
        self._timeout = timeout_seconds
        self._transport = transport
        self._last_request_by_host: Dict[str, float] = {}
        self._robots_cache: Dict[str, Optional[RobotFileParser]] = {}

    def _respect_rate_limit(self, host: str, min_interval: float) -> None:
        if min_interval <= 0:
            return
        now = time.monotonic()
        last = self._last_request_by_host.get(host)
        if last is not None:
            elapsed = now - last
            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)
        self._last_request_by_host[host] = time.monotonic()

    def _is_robots_allowed(self, client: httpx.Client, url: str) -> bool:
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        rp = self._robots_cache.get(base)
        if base not in self._robots_cache:
            robots_url = f"{base}/robots.txt"
            try:
                resp = client.get(robots_url, timeout=self._timeout)
                if resp.status_code == 200:
                    parser = RobotFileParser()
                    parser.parse(resp.text.splitlines())
                    rp = parser
                else:
                    rp = None
            except httpx.HTTPError:
                rp = None
            self._robots_cache[base] = rp

        if rp is None:
            return True
        return rp.can_fetch(self._user_agent, url)

    def fetch(self, url: str, *, rate_limit_seconds: float = 1.0) -> FetchResult:
        """Fetch an allowlisted URL without bypassing robots.txt or CAPTCHAs."""
        if not is_url_allowlisted(url, self._allowed_domains):
            return FetchResult(
                url=url,
                status="blocked_allowlist",
                detail="URL host is not in the official domain allowlist.",
            )

        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()

        with httpx.Client(
            headers={"User-Agent": self._user_agent},
            follow_redirects=True,
            timeout=self._timeout,
            transport=self._transport,
        ) as client:
            if not self._is_robots_allowed(client, url):
                return FetchResult(
                    url=url,
                    status="blocked_robots",
                    detail="Blocked by site robots.txt policy.",
                )

            self._respect_rate_limit(host, rate_limit_seconds)
            try:
                response = client.get(url)
            except httpx.HTTPError as exc:
                return FetchResult(
                    url=url,
                    status="inaccessible",
                    detail=f"Network/HTTP error: {type(exc).__name__}",
                )

            final_url = str(response.url)
            if not is_url_allowlisted(final_url, self._allowed_domains):
                return FetchResult(
                    url=final_url,
                    status="blocked_allowlist",
                    http_status=response.status_code,
                    detail="Redirect target is outside the official domain allowlist.",
                )

            if response.status_code >= 400:
                return FetchResult(
                    url=final_url,
                    status="inaccessible",
                    http_status=response.status_code,
                    detail=f"HTTP {response.status_code}",
                )

            raw = response.content
            content_type = response.headers.get("content-type", "").lower()

            if "text/html" in content_type or "text/plain" in content_type:
                lowered = response.text.lower()
                if any(marker in lowered for marker in CAPTCHA_MARKERS):
                    return FetchResult(
                        url=final_url,
                        status="blocked_captcha",
                        http_status=response.status_code,
                        content_type=content_type,
                        detail="CAPTCHA or anti-bot challenge detected; manual review required.",
                    )

            digest = hashlib.sha256(raw).hexdigest()
            return FetchResult(
                url=final_url,
                status="fetched",
                http_status=response.status_code,
                content_type=content_type,
                content_sha256=digest,
                retrieved_at=datetime.now(timezone.utc),
                raw_bytes=raw,
            )
