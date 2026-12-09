"""Shared provider plumbing: errors, retrying HTTP, usage tracking."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

import httpx

log = logging.getLogger("plagix.providers")

# httpx/httpcore log full request URLs at INFO. Some providers (OpenAlex) take the API key and the
# searched sentence as query parameters, so those URLs must never reach the logs.
for _name in ("httpx", "httpcore"):
    logging.getLogger(_name).setLevel(logging.WARNING)


class ProviderUnavailable(Exception):
    """Provider not configured / not implemented. Message is safe to show to users."""


class ProviderError(Exception):
    """Provider call failed. Message is safe to show to users (no secrets, no payloads)."""

    def __init__(self, message: str, *, status_code: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


class ProviderSchemaError(ProviderError):
    """Provider response did not match the documented schema."""


@dataclass
class UsageCounter:
    requests: int = 0
    failures: int = 0
    units: dict[str, float] = field(default_factory=lambda: defaultdict(float))


class UsageTracker:
    def __init__(self):
        self._c: dict[str, UsageCounter] = defaultdict(UsageCounter)

    def request(self, provider: str):
        self._c[provider].requests += 1

    def failure(self, provider: str):
        self._c[provider].failures += 1

    def add(self, provider: str, unit: str, amount: float):
        self._c[provider].units[unit] += amount

    def snapshot(self) -> dict[str, dict[str, Any]]:
        return {
            p: {"requests": c.requests, "failures": c.failures, "units": dict(c.units)} for p, c in self._c.items()
        }


usage = UsageTracker()


async def request_with_retry(
    client: httpx.AsyncClient,
    provider: str,
    method: str,
    url: str,
    *,
    attempts: int = 3,
    base_delay: float = 1.0,
    **kwargs,
) -> httpx.Response:
    """Retries on 429/5xx/transport errors with exponential backoff. Never logs bodies."""
    last_exc: Exception | None = None
    for attempt in range(attempts):
        usage.request(provider)
        try:
            resp = await client.request(method, url, **kwargs)
        except httpx.TimeoutException:
            last_exc = ProviderError(f"{provider} did not respond in time.", retryable=True)
            log.warning("%s timeout (attempt %d)", provider, attempt + 1)
        except httpx.TransportError:
            last_exc = ProviderError(f"Could not connect to {provider}.", retryable=True)
            log.warning("%s transport error (attempt %d)", provider, attempt + 1)
        else:
            if resp.status_code == 429 or resp.status_code >= 500:
                last_exc = ProviderError(
                    f"{provider} is rate-limited or unavailable (HTTP {resp.status_code}).",
                    status_code=resp.status_code,
                    retryable=True,
                )
                log.warning("%s HTTP %d (attempt %d)", provider, resp.status_code, attempt + 1)
                retry_after = resp.headers.get("retry-after")
                if retry_after and retry_after.isdigit() and attempt < attempts - 1:
                    await asyncio.sleep(min(int(retry_after), 30))
                    continue
            else:
                return resp
        if attempt < attempts - 1:
            await asyncio.sleep(base_delay * (2**attempt))
    usage.failure(provider)
    assert last_exc is not None
    raise last_exc
