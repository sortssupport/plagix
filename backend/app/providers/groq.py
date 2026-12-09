"""Groq adapter (OpenAI-compatible chat completions). Verified against console.groq.com/docs on 2026-12-09.

Groq is used ONLY to explain results that PLAGIX already computed. It is not an AI-authorship
detector and must never produce AI-likelihood scores.

- POST {base}/chat/completions, Authorization: Bearer <key>
- GET  {base}/models  -> {"object": "list", "data": [{"id", "active", "context_window", ...}]}
- Errors: {"error": {"message", "type"}}; 401 invalid key, 404 unknown model, 429 rate limit
  (retry-after seconds), 498 flex capacity, 5xx transient.
- Rate-limit headers: x-ratelimit-remaining-requests (per day), x-ratelimit-remaining-tokens (per minute).
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import Settings
from app.providers.base import ProviderError, ProviderSchemaError, ProviderUnavailable, request_with_retry, usage

NAME = "groq"
MODELS_CACHE_SECONDS = 600


@dataclass
class Completion:
    text: str
    model: str
    finish_reason: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    request_id: str | None


class GroqClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http
        self._models: tuple[float, set[str]] | None = None
        self._lock = asyncio.Lock()
        self.last_rate_limit: dict[str, str] = {}

    # ------------------------------------------------------------------ config

    @property
    def base(self) -> str:
        return self.s.groq_api_base_url.rstrip("/")

    @property
    def configured(self) -> bool:
        return bool(self.s.groq_api_key and self.s.groq_api_key.get_secret_value() and self.s.groq_model)

    def availability_problem(self) -> str | None:
        if not self.s.enable_groq:
            return "Groq disabled (ENABLE_GROQ=false)."
        if not (self.s.groq_api_key and self.s.groq_api_key.get_secret_value()):
            return "Groq API key is not configured (GROQ_API_KEY)."
        if not self.s.groq_model:
            return "Groq model is not configured (GROQ_MODEL)."
        if not self.base.startswith("https://"):
            return "GROQ_API_BASE_URL must use HTTPS."
        return None

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.s.groq_api_key.get_secret_value()}", "Content-Type": "application/json"}

    def _record_rate_limit(self, resp: httpx.Response) -> None:
        keys = (
            "x-ratelimit-remaining-requests",
            "x-ratelimit-remaining-tokens",
            "x-ratelimit-reset-requests",
            "x-ratelimit-reset-tokens",
        )
        found = {k: resp.headers[k] for k in keys if k in resp.headers}
        if found:
            self.last_rate_limit = found

    @staticmethod
    def _error_message(resp: httpx.Response) -> str:
        try:
            err = resp.json().get("error") or {}
            return str(err.get("message") or "")[:200]
        except ValueError:
            return ""

    # ------------------------------------------------------------------ models

    async def available_models(self, force: bool = False) -> set[str]:
        problem = self.availability_problem()
        if problem:
            raise ProviderUnavailable(problem)
        async with self._lock:
            if not force and self._models and time.monotonic() - self._models[0] < MODELS_CACHE_SECONDS:
                return self._models[1]
            resp = await request_with_retry(
                self.http, NAME, "GET", f"{self.base}/models", headers=self._headers(),
                timeout=self.s.groq_timeout_seconds, attempts=self.s.groq_max_retries + 1,
            )
            if resp.status_code in (401, 403):
                usage.failure(NAME)
                raise ProviderError("Groq rejected the configured API key.", status_code=resp.status_code)
            if resp.status_code != 200:
                usage.failure(NAME)
                raise ProviderError(f"Groq model list request failed (HTTP {resp.status_code}).", status_code=resp.status_code)
            try:
                data = resp.json()["data"]
                ids = {m["id"] for m in data if isinstance(m, dict) and m.get("active", True) is not False}
            except (ValueError, KeyError, TypeError):
                raise ProviderSchemaError("Unexpected Groq model list response.") from None
            self._models = (time.monotonic(), ids)
            return ids

    async def model_available(self) -> bool:
        return self.s.groq_model in await self.available_models()

    # ------------------------------------------------------------------ chat

    async def chat(self, system: str, user: str, *, max_tokens: int | None = None) -> Completion:
        problem = self.availability_problem()
        if problem:
            raise ProviderUnavailable(problem)
        body: dict[str, Any] = {
            "model": self.s.groq_model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.2,
            "max_completion_tokens": max_tokens or self.s.groq_max_output_tokens,
            "stream": False,
        }
        if self.s.groq_model.startswith("openai/gpt-oss"):
            body["reasoning_effort"] = "low"  # documented for gpt-oss; keeps token use small
        resp = await request_with_retry(
            self.http, NAME, "POST", f"{self.base}/chat/completions", json=body, headers=self._headers(),
            timeout=self.s.groq_timeout_seconds, attempts=self.s.groq_max_retries + 1,
        )
        self._record_rate_limit(resp)
        if resp.status_code in (401, 403):
            usage.failure(NAME)
            raise ProviderError("Groq rejected the configured API key.", status_code=resp.status_code)
        if resp.status_code == 404 or (resp.status_code == 400 and "model" in self._error_message(resp).lower()):
            usage.failure(NAME)
            self._models = None
            raise ProviderError("The configured Groq model is not available (check GROQ_MODEL).", status_code=resp.status_code)
        if resp.status_code == 413:
            usage.failure(NAME)
            raise ProviderError("The request was too large for Groq.", status_code=413)
        if resp.status_code == 498:
            usage.failure(NAME)
            raise ProviderError("Groq is at capacity. Please try again later.", status_code=498)
        if resp.status_code != 200:
            usage.failure(NAME)
            raise ProviderError(f"Groq request failed (HTTP {resp.status_code}).", status_code=resp.status_code)
        try:
            data = resp.json()
            choice = data["choices"][0]
            content = choice["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError
            u = data.get("usage") or {}
        except (ValueError, KeyError, IndexError, TypeError):
            usage.failure(NAME)
            raise ProviderSchemaError("Groq returned an unexpected or empty response.") from None
        pt, ct = u.get("prompt_tokens"), u.get("completion_tokens")
        if isinstance(pt, int):
            usage.add(NAME, "prompt_tokens", pt)
        if isinstance(ct, int):
            usage.add(NAME, "completion_tokens", ct)
        return Completion(
            text=content.strip(),
            model=str(data.get("model") or self.s.groq_model),
            finish_reason=choice.get("finish_reason"),
            prompt_tokens=pt if isinstance(pt, int) else None,
            completion_tokens=ct if isinstance(ct, int) else None,
            request_id=(data.get("x_groq") or {}).get("id") if isinstance(data.get("x_groq"), dict) else None,
        )

    # ------------------------------------------------------------------ status

    async def status(self, deep: bool) -> dict[str, Any]:
        problem = self.availability_problem()
        out: dict[str, Any] = {
            "provider": NAME,
            "enabled": self.s.enable_groq,
            "configured": self.configured,
            "model": self.s.groq_model or None,
            "model_available": None,
            "ok": None if not problem else False,
            "detail": problem or "Configured (not verified).",
            "rate_limit": self.last_rate_limit or None,
        }
        if problem or not deep:
            return out
        try:
            avail = await self.model_available()
            out.update(model_available=avail, ok=avail,
                       detail="Model available." if avail else "Configured model is not in Groq's active model list.")
        except (ProviderError, ProviderUnavailable) as e:
            out.update(ok=False, detail=str(e))
        return out
