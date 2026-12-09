"""OpenAlex works search: academic source discovery (titles + abstracts).

Docs: https://docs.openalex.org/api-entities/works/search-works
- GET {base}/works?search=...&per_page=N&select=...&api_key=KEY (key verified live 2026-12-09).
- Abstracts are delivered as `abstract_inverted_index` ({word: [positions]}) and are rebuilt here.
- Only abstracts are compared: OpenAlex does not provide full texts, so a match is against the
  abstract, never the paper body. The API key goes in the query string and URLs are never logged.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import httpx

from app.config import Settings
from app.providers.base import ProviderError, ProviderSchemaError, ProviderUnavailable, request_with_retry

NAME = "openalex"
SELECT = "id,doi,title,display_name,publication_year,authorships,abstract_inverted_index,primary_location"


@dataclass
class Work:
    openalex_id: str
    title: str
    doi: str | None
    url: str | None
    year: int | None
    authors: list[str] = field(default_factory=list)
    abstract: str = ""


def rebuild_abstract(inv: dict | None) -> str:
    if not isinstance(inv, dict) or not inv:
        return ""
    slots: dict[int, str] = {}
    for word, positions in inv.items():
        if isinstance(positions, list):
            for p in positions:
                if isinstance(p, int) and 0 <= p < 20_000:
                    slots[p] = word
    return " ".join(slots[i] for i in sorted(slots))


class OpenAlexClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http

    def availability_problem(self) -> str | None:
        if not self.s.enable_openalex:
            return "OpenAlex academic search is disabled (ENABLE_OPENALEX=false)."
        if not self.s.openalex_api_base_url.startswith("https://"):
            return "OPENALEX_API_BASE_URL must use HTTPS."
        return None

    async def search(self, query: str, per_page: int | None = None) -> list[Work]:
        problem = self.availability_problem()
        if problem:
            raise ProviderUnavailable(problem)
        params = {
            "search": query,
            "per_page": str(max(1, min(per_page or self.s.openalex_results_per_query, 25))),
            "select": SELECT,
        }
        if self.s.openalex_api_key is not None:
            params["api_key"] = self.s.openalex_api_key.get_secret_value()
        resp = await request_with_retry(
            self.http, NAME, "GET", self.s.openalex_api_base_url.rstrip("/") + "/works",
            params=params, headers={"User-Agent": "PLAGIX/1.0"}, timeout=self.s.source_search_timeout_seconds, attempts=2,
        )
        if resp.status_code in (401, 403):
            raise ProviderError("OpenAlex rejected the configured API key.", status_code=resp.status_code)
        if resp.status_code != 200:
            raise ProviderError(f"OpenAlex search failed (HTTP {resp.status_code}).", status_code=resp.status_code)
        try:
            results = resp.json()["results"]
            if not isinstance(results, list):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            raise ProviderSchemaError("Unexpected OpenAlex response.") from None
        out: list[Work] = []
        for w in results:
            if not isinstance(w, dict) or not isinstance(w.get("id"), str):
                continue
            doi = w.get("doi") if isinstance(w.get("doi"), str) else None
            loc = w.get("primary_location") or {}
            landing = loc.get("landing_page_url") if isinstance(loc, dict) else None
            url = doi or (landing if isinstance(landing, str) else None) or w["id"]
            authors = []
            for a in (w.get("authorships") or [])[:10]:
                name = ((a or {}).get("author") or {}).get("display_name")
                if isinstance(name, str):
                    authors.append(name)
            title = w.get("display_name") or w.get("title") or "Untitled work"
            out.append(
                Work(
                    openalex_id=w["id"],
                    title=str(title)[:300],
                    doi=doi.removeprefix("https://doi.org/") if doi else None,
                    url=url,
                    year=w.get("publication_year") if isinstance(w.get("publication_year"), int) else None,
                    authors=authors,
                    abstract=rebuild_abstract(w.get("abstract_inverted_index"))[: self.s.source_max_chars],
                )
            )
        return out

    async def health(self, deep: bool) -> dict:
        problem = self.availability_problem()
        return {
            "configured": problem is None,
            "ok": None if problem is None else False,
            "detail": problem or ("API key set." if self.s.openalex_api_key else "No API key: anonymous limits apply."),
        }
