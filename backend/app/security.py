"""Rate limiting, internal API key auth, Turnstile verification, safe logging."""

from __future__ import annotations

import hmac
import logging
import time
from collections import defaultdict, deque

import httpx
from fastapi import HTTPException, Request, status

from app.config import Settings, get_settings

log = logging.getLogger("plagix")

TURNSTILE_VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


class RateLimiter:
    """Sliding-window limiter per client key (in-memory; per-process)."""

    def __init__(self, limit: int, window_seconds: float = 60.0):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        q = self._hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            retry = int(self.window - (now - q[0])) + 1
            return False, retry
        q.append(now)
        if len(self._hits) > 50_000:  # bound memory
            for k in [k for k, v in self._hits.items() if not v][:10_000]:
                del self._hits[k]
        return True, 0


def client_ip(request: Request) -> str:
    # Behind a trusted proxy, uvicorn --proxy-headers sets request.client from X-Forwarded-For.
    return request.client.host if request.client else "unknown"


def require_internal_key(request: Request, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    if settings.internal_api_key is None:
        return
    supplied = request.headers.get("x-api-key", "")
    if not hmac.compare_digest(supplied.encode(), settings.internal_api_key.get_secret_value().encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing API key.")


async def verify_turnstile(token: str | None, ip: str, http: httpx.AsyncClient, settings: Settings) -> None:
    """Enforced only when TURNSTILE_SECRET_KEY is configured."""
    if settings.turnstile_secret_key is None:
        return
    if not token:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Human verification is required.")
    try:
        r = await http.post(
            TURNSTILE_VERIFY_URL,
            data={"secret": settings.turnstile_secret_key.get_secret_value(), "response": token, "remoteip": ip},
            timeout=10,
        )
        ok = r.status_code == 200 and r.json().get("success") is True
    except (httpx.HTTPError, ValueError):
        log.warning("turnstile verification request failed")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Human verification is temporarily unavailable.")
    if not ok:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Human verification failed.")


class NoContentFilter(logging.Filter):
    """Defence in depth: drop log records that carry request payloads."""

    def filter(self, record: logging.LogRecord) -> bool:
        return not getattr(record, "contains_user_content", False)
