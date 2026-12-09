"""Crossref REST API: DOI metadata lookup (https://api.crossref.org/works/{doi})."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from app.config import Settings
from app.providers.base import ProviderError, request_with_retry

NAME = "crossref"
API = "https://api.crossref.org/works/"


class CrossrefClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http

    async def lookup(self, doi: str) -> dict[str, Any] | None:
        """Returns normalised metadata, or None if the DOI is not registered with Crossref."""
        params = {"mailto": self.s.crossref_mailto} if self.s.crossref_mailto else None
        resp = await request_with_retry(
            self.http,
            NAME,
            "GET",
            API + quote(doi, safe="/"),
            params=params,
            headers={"User-Agent": "PLAGIX/1.0"},
            timeout=15,
            attempts=2,
        )
        if resp.status_code == 404:
            return None
        if resp.status_code != 200:
            raise ProviderError(f"Crossref lookup failed (HTTP {resp.status_code}).", status_code=resp.status_code)
        try:
            msg = resp.json()["message"]
        except (ValueError, KeyError):
            raise ProviderError("Unexpected Crossref response.") from None
        year = None
        for key in ("issued", "published-print", "published-online"):
            parts = (msg.get(key) or {}).get("date-parts") or []
            if parts and parts[0] and parts[0][0]:
                year = parts[0][0]
                break
        return {
            "doi": msg.get("DOI"),
            "title": (msg.get("title") or [None])[0],
            "authors": [a.get("family") for a in (msg.get("author") or []) if a.get("family")][:20],
            "year": year,
            "container": (msg.get("container-title") or [None])[0],
            "type": msg.get("type"),
        }
