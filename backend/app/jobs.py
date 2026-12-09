"""In-memory job store with TTL expiry.

Document text lives only in process memory and is discarded when a job expires.
MVP limitation: not shared across processes and lost on restart. Run a single worker,
or replace this with a Redis-backed implementation of the same interface.
"""

from __future__ import annotations

import asyncio
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.models import (
    AIDetectionResult,
    AssistedText,
    CitationResult,
    DocumentInfo,
    GrammarResult,
    InternalDuplication,
    LocalSimilarity,
    PlagiarismResult,
    utcnow,
)


@dataclass
class Job:
    id: str
    text: str
    document: DocumentInfo
    created_at: datetime
    expires_at: datetime
    warnings: list[str] = field(default_factory=list)
    plagiarism: PlagiarismResult | None = None
    ai_detection: AIDetectionResult | None = None
    local_similarity: LocalSimilarity | None = None
    duplication: InternalDuplication | None = None
    grammar: GrammarResult | None = None
    citations: CitationResult | None = None
    # AI-assisted explanations (Groq); kept only for the job's TTL, like everything else
    assisted: dict[str, AssistedText] = field(default_factory=dict)
    assist_calls: int = 0
    # Copyleaks bookkeeping (never returned to clients)
    copyleaks_scan_id: str | None = None
    copyleaks_secret: str | None = None
    copyleaks_pending_exports: set[str] = field(default_factory=set)

    def modules(self):
        return [
            m
            for m in (
                self.plagiarism,
                self.ai_detection,
                self.local_similarity,
                self.duplication,
                self.grammar,
                self.citations,
            )
            if m is not None
        ]

    @property
    def completed(self) -> bool:
        return all(m.status.state != "pending" for m in self.modules())


class JobStore:
    def __init__(self, ttl_seconds: int):
        self.ttl = timedelta(seconds=ttl_seconds)
        self._jobs: dict[str, Job] = {}
        self._scan_index: dict[str, str] = {}
        self._lock = asyncio.Lock()

    @staticmethod
    def new_id() -> str:
        return secrets.token_hex(16)

    async def create(self, text: str, document: DocumentInfo) -> Job:
        now = utcnow()
        job = Job(id=self.new_id(), text=text, document=document, created_at=now, expires_at=now + self.ttl)
        async with self._lock:
            self._jobs[job.id] = job
        return job

    async def get(self, job_id: str) -> Job | None:
        job = self._jobs.get(job_id)
        if job and job.expires_at <= utcnow():
            await self.delete(job_id)
            return None
        return job

    async def index_scan(self, scan_id: str, job_id: str) -> None:
        async with self._lock:
            self._scan_index[scan_id] = job_id

    async def by_scan(self, scan_id: str) -> Job | None:
        job_id = self._scan_index.get(scan_id)
        return await self.get(job_id) if job_id else None

    async def delete(self, job_id: str) -> None:
        async with self._lock:
            job = self._jobs.pop(job_id, None)
            if job and job.copyleaks_scan_id:
                self._scan_index.pop(job.copyleaks_scan_id, None)

    async def purge_expired(self) -> int:
        now = utcnow()
        expired = [j.id for j in list(self._jobs.values()) if j.expires_at <= now]
        for jid in expired:
            await self.delete(jid)
        return len(expired)

    def __len__(self) -> int:
        return len(self._jobs)
