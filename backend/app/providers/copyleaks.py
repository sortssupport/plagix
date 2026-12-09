"""Copyleaks plagiarism adapter (docs.copyleaks.com, verified 2026-12-09).

Flow: login (token cached ~48h) -> PUT submit/file/{scanId} -> webhook {STATUS}
-> on `completed`: normalise summary + POST export of per-result passages
-> Copyleaks POSTs each result to our export endpoint -> `export-completed`.

There is no documented scan-status GET endpoint; completion relies on webhooks and a
server-side timeout. See API_INTEGRATION.md.
"""

from __future__ import annotations

import asyncio
import base64
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from app.config import Settings
from app.models import HighlightSpan, Source
from app.providers.base import ProviderError, ProviderSchemaError, ProviderUnavailable, request_with_retry, usage

LOGIN_URL = "https://id.copyleaks.com/v3/account/login/api"
API = "https://api.copyleaks.com"
NAME = "copyleaks"
WEBHOOK_TOKEN_HEADER = "X-Plagix-Webhook-Token"

RESULT_CATEGORIES = {
    "internet": "web",
    "database": "copyleaks_database",
    "batch": "batch",
    "repositories": "repository",
}
MATCH_KINDS = {"identical": "identical", "minorChanges": "minor_changes", "relatedMeaning": "related_meaning"}


def new_scan_id() -> str:
    # 's' + 32 hex chars = 33 chars, within [a-z0-9] and 3..36; hex cannot spell the banned 'google'.
    return "s" + secrets.token_hex(16)


class CopyleaksClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http
        self._token: str | None = None
        self._token_expiry: datetime | None = None
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------ config

    @property
    def configured(self) -> bool:
        return bool(self.s.copyleaks_email and self.s.copyleaks_api_key)

    def availability_problem(self) -> str | None:
        if not self.s.enable_copyleaks:
            return "Copyleaks is disabled (ENABLE_COPYLEAKS=false)."
        if not self.configured:
            return "Copyleaks credentials are not configured (COPYLEAKS_EMAIL, COPYLEAKS_API_KEY)."
        if not self.s.public_base_url.startswith("https://"):
            return "PUBLIC_BASE_URL (HTTPS) is not configured; Copyleaks cannot deliver scan results."
        return None

    # ------------------------------------------------------------------ auth

    async def token(self) -> str:
        if not self.configured:
            raise ProviderUnavailable(self.availability_problem() or "Copyleaks is not configured.")
        async with self._lock:
            now = datetime.now(UTC)
            if self._token and self._token_expiry and now < self._token_expiry - timedelta(minutes=10):
                return self._token
            resp = await request_with_retry(
                self.http,
                NAME,
                "POST",
                LOGIN_URL,
                json={"email": self.s.copyleaks_email, "key": self.s.copyleaks_api_key.get_secret_value()},
                headers={"Accept": "application/json"},
                timeout=20,
            )
            if resp.status_code in (400, 401, 403):
                usage.failure(NAME)
                raise ProviderError("Copyleaks rejected the configured credentials.", status_code=resp.status_code)
            if resp.status_code != 200:
                usage.failure(NAME)
                raise ProviderError(f"Copyleaks login failed (HTTP {resp.status_code}).", status_code=resp.status_code)
            try:
                body = resp.json()
                token = body["access_token"]
                expires = datetime.fromisoformat(body[".expires"]).astimezone(UTC)
            except (ValueError, KeyError, TypeError):
                raise ProviderSchemaError("Unexpected Copyleaks login response.") from None
            self._token, self._token_expiry = token, expires
            return token

    async def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {await self.token()}", "Content-Type": "application/json"}

    # ------------------------------------------------------------------ submit

    def webhook_base(self) -> str:
        return self.s.public_base_url.rstrip("/") + "/api/webhooks/copyleaks"

    async def submit(self, scan_id: str, text: str, secret: str) -> None:
        problem = self.availability_problem()
        if problem:
            raise ProviderUnavailable(problem)
        body = {
            "base64": base64.b64encode(text.encode("utf-8")).decode("ascii"),
            "filename": "document.txt",
            "properties": {
                "action": 0,
                "sandbox": self.s.copyleaks_sandbox,
                "expiration": 1,  # hours retained at Copyleaks after completion (minimum allowed)
                "developerPayload": secret,
                "webhooks": {
                    "status": f"{self.webhook_base()}/{{STATUS}}/{scan_id}",
                    "statusHeaders": [[WEBHOOK_TOKEN_HEADER, secret]],
                },
                "scanning": {"internet": True},
                # Never add user documents to the shared Copyleaks database (default not documented).
                "indexing": {"copyleaksDb": False},
            },
        }
        resp = await request_with_retry(
            self.http,
            NAME,
            "PUT",
            f"{API}/v3/scans/submit/file/{scan_id}",
            json=body,
            headers=await self._auth_headers(),
            timeout=60,
        )
        if resp.status_code == 401:
            self._token = None
            raise ProviderError("Copyleaks authorization failed.", status_code=401)
        if resp.status_code == 402:
            raise ProviderError("Copyleaks account has insufficient credits.", status_code=402)
        if resp.status_code not in (200, 201):
            raise ProviderError(f"Copyleaks rejected the scan (HTTP {resp.status_code}).", status_code=resp.status_code)

    async def start_export(self, scan_id: str, result_ids: list[str], secret: str) -> None:
        base = f"{self.webhook_base()}/export/{scan_id}"
        hdrs = [[WEBHOOK_TOKEN_HEADER, secret]]
        body = {
            "completionWebhook": f"{base}/completed",
            "completionWebhookHeaders": hdrs,
            "maxRetries": 3,
            "developerPayload": secret,
            "results": [
                {"id": rid, "endpoint": f"{base}/result/{rid}", "verb": "POST", "headers": hdrs} for rid in result_ids
            ],
        }
        export_id = "e" + secrets.token_hex(8)
        resp = await request_with_retry(
            self.http,
            NAME,
            "POST",
            f"{API}/v3/downloads/{scan_id}/export/{export_id}",
            json=body,
            headers=await self._auth_headers(),
            timeout=30,
            attempts=2,  # export endpoint: 5 calls / 15 min / scan
        )
        if resp.status_code not in (200, 202, 204):
            raise ProviderError(f"Copyleaks export request failed (HTTP {resp.status_code}).", status_code=resp.status_code)

    async def health(self, deep: bool) -> dict[str, Any]:
        problem = self.availability_problem()
        if problem:
            return {"configured": False, "ok": False, "detail": problem}
        if not deep:
            return {"configured": True, "ok": None, "detail": "Credentials present (not verified)."}
        try:
            await self.token()
            return {"configured": True, "ok": True, "detail": "Login succeeded."}
        except (ProviderError, ProviderUnavailable) as e:
            return {"configured": True, "ok": False, "detail": str(e)}


# ---------------------------------------------------------------------- payload parsing


def parse_completed(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalise the documented `completed` webhook payload."""
    try:
        results = payload["results"]
        score = results["score"]
        doc = payload.get("scannedDocument") or {}
        sources: list[Source] = []
        for key, category in RESULT_CATEGORIES.items():
            for r in results.get(key) or []:
                sources.append(
                    Source(
                        id=str(r["id"]),
                        category=category,
                        title=str(r.get("title") or "Untitled source"),
                        url=r.get("url") if key == "internet" else None,
                        introduction=r.get("introduction"),
                        matched_words=int(r.get("matchedWords") or 0),
                        retrieval="summary_only",
                    )
                )
        sources.sort(key=lambda s: s.matched_words, reverse=True)
        return {
            "aggregated_score": float(score["aggregatedScore"]),
            "identical_words": int(score.get("identicalWords") or 0),
            "minor_changed_words": int(score.get("minorChangedWords") or 0),
            "related_meaning_words": int(score.get("relatedMeaningWords") or 0),
            "total_words": int(doc.get("totalWords") or 0) or None,
            "credits": doc.get("credits"),
            "sources": sources,
        }
    except (KeyError, TypeError, ValueError):
        raise ProviderSchemaError("Copyleaks result did not match the documented schema.") from None


def parse_export_result(payload: dict[str, Any], source_id: str, text_len: int) -> list[HighlightSpan]:
    """Extract highlight spans in the *submitted* document from an exported result."""
    spans: list[HighlightSpan] = []
    try:
        comparison = payload["text"]["comparison"]
    except (KeyError, TypeError):
        raise ProviderSchemaError("Copyleaks export result did not match the documented schema.") from None
    for key, kind in MATCH_KINDS.items():
        block = comparison.get(key) or {}
        chars = (block.get("suspected") or {}).get("chars") or {}
        starts, lengths = chars.get("starts") or [], chars.get("lengths") or []
        for s, n in zip(starts, lengths, strict=False):
            if isinstance(s, int) and isinstance(n, int) and n > 0 and 0 <= s < text_len:
                spans.append(HighlightSpan(start=s, end=min(s + n, text_len), kind=kind, source_id=source_id))
    return spans


def parse_error(payload: dict[str, Any]) -> str:
    err = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(err, dict):
        ident = str(err.get("id") or err.get("type") or "error")
        known = {
            "insufficient_credits": "Copyleaks account has insufficient credits.",
            "invalid_credentials": "Copyleaks rejected the configured credentials.",
        }
        return known.get(ident, f"Copyleaks reported a scan error ({ident}).")
    return "Copyleaks reported a scan error."
