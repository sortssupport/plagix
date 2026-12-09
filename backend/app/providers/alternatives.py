"""Optional alternative AI-detection providers: interfaces only.

They stay disabled until each provider's current API documentation has been verified and an
adapter written against it. Selecting one via AI_DETECTION_PROVIDER without an implementation
reports 'unavailable'; it never falls back to a fabricated result.
"""

from __future__ import annotations

from typing import Any, Protocol

from app.providers.base import ProviderUnavailable


class AIDetector(Protocol):
    configured: bool

    async def predict(self, text: str) -> dict[str, Any]: ...

    async def health(self, deep: bool) -> dict[str, Any]: ...


class _NotImplementedDetector:
    name = "unknown"
    docs = ""

    def __init__(self, api_key_present: bool):
        self.configured = api_key_present

    async def predict(self, text: str) -> dict[str, Any]:
        raise ProviderUnavailable(f"{self.name} adapter is not implemented yet (see {self.docs}).")

    async def health(self, deep: bool) -> dict[str, Any]:
        return {"configured": self.configured, "ok": False, "detail": "Adapter not implemented."}


class OriginalityDetector(_NotImplementedDetector):
    name = "Originality.ai"
    docs = "https://docs.originality.ai/"


class WinstonDetector(_NotImplementedDetector):
    name = "Winston AI"
    docs = "https://winstonai.ai/api-docs"
