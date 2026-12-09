"""Process-wide service container, created in the FastAPI lifespan."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

import httpx

from app.config import Settings
from app.jobs import JobStore
from app.providers.alternatives import OriginalityDetector, WinstonDetector
from app.providers.copyleaks import CopyleaksClient
from app.providers.crossref import CrossrefClient
from app.providers.gptzero import GPTZeroClient
from app.providers.groq import GroqClient
from app.providers.languagetool import LanguageToolClient
from app.providers.openalex import OpenAlexClient
from app.providers.tavily import TavilyClient
from app.security import RateLimiter


@dataclass
class Services:
    settings: Settings
    http: httpx.AsyncClient
    store: JobStore
    copyleaks: CopyleaksClient
    gptzero: GPTZeroClient
    groq: GroqClient
    languagetool: LanguageToolClient
    crossref: CrossrefClient
    tavily: TavilyClient
    openalex: OpenAlexClient
    limiter: RateLimiter
    tasks: set[asyncio.Task] = field(default_factory=set)

    @classmethod
    def build(cls, settings: Settings, http: httpx.AsyncClient | None = None) -> Services:
        http = http or httpx.AsyncClient(timeout=httpx.Timeout(30.0), follow_redirects=False)
        return cls(
            settings=settings,
            http=http,
            store=JobStore(settings.job_ttl_seconds),
            copyleaks=CopyleaksClient(settings, http),
            gptzero=GPTZeroClient(settings, http),
            groq=GroqClient(settings, http),
            languagetool=LanguageToolClient(settings, http),
            crossref=CrossrefClient(settings, http),
            tavily=TavilyClient(settings, http),
            openalex=OpenAlexClient(settings, http),
            limiter=RateLimiter(settings.rate_limit_per_minute),
        )

    @property
    def ai_detector(self):
        name = self.settings.ai_detection_provider.lower()
        if name == "originality":
            return "originality", OriginalityDetector(self.settings.originality_api_key is not None)
        if name == "winston":
            return "winston", WinstonDetector(self.settings.winston_api_key is not None)
        return "gptzero", self.gptzero

    def spawn(self, coro) -> asyncio.Task:
        """Keep a strong reference to background tasks so they are not garbage-collected."""
        task = asyncio.create_task(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    async def aclose(self):
        for t in list(self.tasks):
            t.cancel()
        await self.http.aclose()
