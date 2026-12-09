"""Tavily Search API: web source discovery for plagiarism checks.

Docs (verified 2026-12-09): https://docs.tavily.com/documentation/api-reference/endpoint/search
- POST {base}/search, `Authorization: Bearer <key>`; `search_depth="basic"` costs 1 credit.
- `include_raw_content="text"` returns the page text, so PLAGIX never fetches arbitrary URLs itself.
- Errors: {"detail": {"error": str}}; 401 bad key, 432 plan limit, 433 pay-as-you-go limit, 429 rate limit.
- GET {base}/usage reports plan usage and costs no credits.

Only short sentence-length queries are sent, never the whole document.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx

from app.config import Settings
from app.providers.base import ProviderError, ProviderSchemaError, ProviderUnavailable, request_with_retry, usage

NAME = "tavily"
USAGE_TTL_SECONDS = 60


@dataclass
class WebResult:
    title: str
    url: str
    snippet: str
    content: str  # raw page text when available, otherwise the snippet
    score: float | None


class TavilyClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http
        self._usage_cache: tuple[float, int | None] | None = None
        self.credits_used_here = 0  # since process start; fallback when /usage is unreachable

    def availability_problem(self) -> str | None:
        if not self.s.enable_tavily_search:
            return "Tavily web search is disabled (ENABLE_TAVILY_SEARCH=false)."
        if self.s.tavily_api_key is None:
            return "Tavily API key is not configured."
        if not self.s.tavily_api_base_url.startswith("https://"):
            return "TAVILY_API_BASE_URL must use HTTPS."
        return None

    @property
    def _headers(self) -> dict[str, str]:
        assert self.s.tavily_api_key is not None
        return {"Authorization": f"Bearer {self.s.tavily_api_key.get_secret_value()}"}

    async def plan_usage(self) -> int | None:
        """Credits used this billing period according to Tavily (cached briefly). None if unknown."""
        now = time.monotonic()
        if self._usage_cache and now - self._usage_cache[0] < USAGE_TTL_SECONDS:
            return self._usage_cache[1]
        used: int | None = None
        try:
            resp = await request_with_retry(
                self.http, NAME, "GET", self.s.tavily_api_base_url.rstrip("/") + "/usage",
                headers=self._headers, timeout=10, attempts=1,
            )
            if resp.status_code == 200:
                data = resp.json()
                acct = data.get("account") or {}
                key = data.get("key") or {}
                raw = acct.get("plan_usage", key.get("usage"))
                used = int(raw) if isinstance(raw, int | float) else None
        except (ProviderError, ValueError):
            used = None
        self._usage_cache = (now, used)
        return used

    async def remaining_credits(self) -> int:
        """Credits that may still be spent before TAVILY_MONTHLY_CREDIT_LIMIT is reached."""
        used = await self.plan_usage()
        if used is None:
            used = self.credits_used_here
        return max(0, self.s.tavily_monthly_credit_limit - used)

    async def search(self, query: str, max_results: int | None = None) -> list[WebResult]:
        problem = self.availability_problem()
        if problem:
            raise ProviderUnavailable(problem)
        body = {
            "query": query,
            "search_depth": "basic",
            "max_results": max(1, min(max_results or self.s.tavily_results_per_query, 20)),
            "include_raw_content": "text",
            "include_answer": False,
            "include_images": False,
            "include_usage": True,
        }
        resp = await request_with_retry(
            self.http, NAME, "POST", self.s.tavily_api_base_url.rstrip("/") + "/search",
            json=body, headers=self._headers, timeout=self.s.source_search_timeout_seconds, attempts=2,
        )
        if resp.status_code == 401:
            raise ProviderError("Tavily rejected the configured API key.", status_code=401)
        if resp.status_code in (432, 433):
            raise ProviderError("Tavily credit limit reached for this plan.", status_code=resp.status_code)
        if resp.status_code != 200:
            raise ProviderError(f"Tavily search failed (HTTP {resp.status_code}).", status_code=resp.status_code)
        try:
            data = resp.json()
            results = data["results"]
            if not isinstance(results, list):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            raise ProviderSchemaError("Unexpected Tavily response.") from None
        credits = (data.get("usage") or {}).get("credits", 1)
        credits = credits if isinstance(credits, int | float) else 1
        self.credits_used_here += int(credits)
        usage.add(NAME, "credits", float(credits))
        if self._usage_cache and self._usage_cache[1] is not None:
            self._usage_cache = (self._usage_cache[0], self._usage_cache[1] + int(credits))
        out: list[WebResult] = []
        for r in results:
            if not isinstance(r, dict):
                continue
            url = r.get("url")
            if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                continue
            snippet = r.get("content") if isinstance(r.get("content"), str) else ""
            raw = r.get("raw_content") if isinstance(r.get("raw_content"), str) else ""
            out.append(
                WebResult(
                    title=(r.get("title") or url)[:300] if isinstance(r.get("title"), str) else url,
                    url=url,
                    snippet=snippet[:500],
                    content=(raw or snippet)[: self.s.source_max_chars],
                    score=r.get("score") if isinstance(r.get("score"), int | float) else None,
                )
            )
        return out

    async def health(self, deep: bool) -> dict:
        problem = self.availability_problem()
        out: dict = {"configured": problem is None, "ok": None if problem is None else False, "detail": problem or ""}
        if problem is None:
            used = await self.plan_usage() if deep else None
            out["monthly_credit_limit"] = self.s.tavily_monthly_credit_limit
            out["plan_usage"] = used
            if deep:
                out["ok"] = used is not None
                out["detail"] = "Usage endpoint reachable." if used is not None else "Could not read Tavily usage."
        return out
