"""LanguageTool HTTP API adapter (POST {base}/v2/check)."""

from __future__ import annotations

from typing import Any

import httpx

from app.config import Settings
from app.models import GrammarIssue
from app.providers.base import ProviderError, ProviderSchemaError, ProviderUnavailable, request_with_retry

NAME = "languagetool"


class LanguageToolClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http

    @property
    def configured(self) -> bool:
        return self.s.languagetool_api_url.startswith(("https://", "http://localhost", "http://127.0.0.1"))

    async def check(self, text: str, language: str = "auto") -> list[GrammarIssue]:
        if not self.configured:
            raise ProviderUnavailable("LanguageTool is not configured (LANGUAGETOOL_API_URL).")
        data = {"text": text, "language": language or "auto"}
        if self.s.languagetool_username and self.s.languagetool_api_key:
            data["username"] = self.s.languagetool_username
            data["apiKey"] = self.s.languagetool_api_key.get_secret_value()
        resp = await request_with_retry(
            self.http, NAME, "POST", self.s.languagetool_api_url.rstrip("/") + "/v2/check", data=data, timeout=60
        )
        if resp.status_code != 200:
            raise ProviderError(f"LanguageTool request failed (HTTP {resp.status_code}).", status_code=resp.status_code)
        try:
            return parse_matches(resp.json(), len(text))
        except (ValueError, KeyError, TypeError):
            raise ProviderSchemaError("Unexpected LanguageTool response.") from None

    async def health(self, deep: bool) -> dict[str, Any]:
        if not self.configured:
            return {"configured": False, "ok": False, "detail": "LANGUAGETOOL_API_URL not set."}
        return {"configured": True, "ok": None, "detail": "URL configured."}


def parse_matches(body: dict[str, Any], text_len: int) -> list[GrammarIssue]:
    issues = []
    for m in body["matches"]:
        off, length = int(m["offset"]), int(m["length"])
        if off < 0 or off >= text_len:
            continue
        rule = m.get("rule") or {}
        cat = (rule.get("category") or {}).get("name") or rule.get("issueType") or "Grammar"
        issues.append(
            GrammarIssue(
                start=off,
                end=min(off + length, text_len),
                message=str(m.get("message") or ""),
                category=str(cat),
                rule_id=rule.get("id"),
                replacements=[r["value"] for r in (m.get("replacements") or [])[:5] if isinstance(r, dict) and "value" in r],
                source="languagetool",
            )
        )
    return issues
