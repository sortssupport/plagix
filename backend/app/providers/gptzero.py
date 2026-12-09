"""GPTZero AI-detection adapter (docs.gptzero.me, verified 2026-12-09).

Confirmed fields: version, documents[].predicted_class, class_probabilities{human,ai,mixed},
confidence_category, result_message. Sentence/paragraph fields are parsed only if present
and flagged as unverified (sentence_level_schema_verified=False).
"""

from __future__ import annotations

from typing import Any

import httpx

from app.config import Settings
from app.models import AIParagraph, AISentence
from app.providers.base import ProviderError, ProviderSchemaError, ProviderUnavailable, request_with_retry, usage

API = "https://api.gptzero.me"
NAME = "gptzero"
MAX_CHARS = 150_000

CATEGORY_AI = "AI-like patterns detected"
CATEGORY_HUMAN = "Human-like patterns detected"
CATEGORY_MIXED = "Mixed writing patterns"
CATEGORY_INCONCLUSIVE = "Inconclusive"
_CLASS_MAP = {"ai": CATEGORY_AI, "human": CATEGORY_HUMAN, "mixed": CATEGORY_MIXED}


class GPTZeroClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http

    @property
    def configured(self) -> bool:
        return (
            self.s.enable_gptzero
            and self.s.gptzero_api_key is not None
            and bool(self.s.gptzero_api_key.get_secret_value())
        )

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.s.gptzero_api_key.get_secret_value(), "Content-Type": "application/json"}

    async def predict(self, text: str) -> dict[str, Any]:
        if not self.configured:
            raise ProviderUnavailable(
                "No validated AI detector is configured. GPTZero is disabled (ENABLE_GPTZERO=false)."
                if not self.s.enable_gptzero
                else "GPTZero API key is not configured (GPTZERO_API_KEY)."
            )
        if len(text) > MAX_CHARS:
            raise ProviderError(f"Text exceeds GPTZero's {MAX_CHARS:,}-character limit.")
        resp = await request_with_retry(
            self.http, NAME, "POST", f"{API}/v2/predict/text", json={"document": text}, headers=self._headers(), timeout=90
        )
        if resp.status_code in (401, 403):
            usage.failure(NAME)
            raise ProviderError("GPTZero rejected the configured API key.", status_code=resp.status_code)
        if resp.status_code == 400:
            usage.failure(NAME)
            raise ProviderError("GPTZero rejected the text (it may exceed the plan's limit).", status_code=400)
        if resp.status_code != 200:
            usage.failure(NAME)
            raise ProviderError(f"GPTZero request failed (HTTP {resp.status_code}).", status_code=resp.status_code)
        try:
            body = resp.json()
        except ValueError:
            raise ProviderSchemaError("GPTZero returned a non-JSON response.") from None
        usage.add(NAME, "characters", len(text))
        return parse_prediction(body, text)

    async def health(self, deep: bool) -> dict[str, Any]:
        if not self.configured:
            return {"configured": False, "ok": False, "detail": "GPTZERO_API_KEY not set."}
        if not deep:
            return {"configured": True, "ok": None, "detail": "Key present (not verified)."}
        try:
            r = await self.http.get(f"{API}/v3/usage-stats", headers=self._headers(), timeout=15)
            return {"configured": True, "ok": r.status_code == 200, "detail": f"HTTP {r.status_code}"}
        except httpx.HTTPError:
            return {"configured": True, "ok": False, "detail": "Could not reach GPTZero."}


def _prob(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and 0.0 <= float(v) <= 1.0 else None


def parse_prediction(body: dict[str, Any], text: str) -> dict[str, Any]:
    try:
        doc = body["documents"][0]
    except (KeyError, IndexError, TypeError):
        raise ProviderSchemaError("GPTZero response did not contain a document result.") from None
    if not isinstance(doc, dict):
        raise ProviderSchemaError("GPTZero response did not contain a document result.")

    predicted = doc.get("predicted_class")
    probs_raw = doc.get("class_probabilities")
    probs = None
    if isinstance(probs_raw, dict):
        probs = {k: p for k in ("human", "ai", "mixed") if (p := _prob(probs_raw.get(k))) is not None} or None
    category = _CLASS_MAP.get(predicted, CATEGORY_INCONCLUSIVE) if isinstance(predicted, str) else CATEGORY_INCONCLUSIVE

    # Optional, schema-unverified sentence/paragraph detail.
    sentences: list[AISentence] = []
    cursor = 0
    for s in doc.get("sentences") or []:
        if not isinstance(s, dict) or not isinstance(s.get("sentence"), str):
            continue
        st = s["sentence"]
        idx = text.find(st.strip(), cursor) if st.strip() else -1
        start, end = (idx, idx + len(st.strip())) if idx >= 0 else (None, None)
        if idx >= 0:
            cursor = idx + len(st.strip())
        hl = s.get("highlight_sentence_for_ai")
        sentences.append(
            AISentence(
                text=st,
                start=start,
                end=end,
                generated_prob=_prob(s.get("generated_prob")),
                highlighted_as_ai=hl if isinstance(hl, bool) else None,
            )
        )
    paragraphs: list[AIParagraph] = []
    for p in doc.get("paragraphs") or []:
        if isinstance(p, dict) and isinstance(p.get("start_sentence_index"), int) and isinstance(p.get("num_sentences"), int):
            paragraphs.append(
                AIParagraph(
                    start_sentence_index=p["start_sentence_index"],
                    num_sentences=p["num_sentences"],
                    completely_generated_prob=_prob(p.get("completely_generated_prob")),
                )
            )
    return {
        "category": category,
        "provider_predicted_class": predicted if isinstance(predicted, str) else None,
        "class_probabilities": probs,
        "confidence_category": doc.get("confidence_category") if isinstance(doc.get("confidence_category"), str) else None,
        "provider_message": doc.get("result_message") if isinstance(doc.get("result_message"), str) else None,
        "model_version": body.get("version") if isinstance(body.get("version"), str) else None,
        "sentences": sentences,
        "paragraphs": paragraphs,
    }
