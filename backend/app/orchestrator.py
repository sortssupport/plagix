"""Unified analysis workflow.

Each module runs independently; a failure in one never blocks or alters another, and a
failed module reports its failure instead of a value.
"""

from __future__ import annotations

import asyncio
import hmac
import logging
import secrets
from typing import Any

from fastapi import HTTPException, status

from app.engines import citations as cit
from app.engines import sources as srcs
from app.engines import similarity as sim
from app.engines import writing
from app.jobs import Job
from app.models import (
    AIDetectionResult,
    AnalysisReport,
    AnalyzeRequest,
    CitationEntry,
    CitationResult,
    DocumentInfo,
    DuplicatePairOut,
    GrammarResult,
    InternalDuplication,
    LocalPassage,
    LocalReference,
    LocalSimilarity,
    PlagiarismResult,
    ProviderStatus,
    SearchCoverage,
    Source,
    SourceMatch,
    HighlightSpan,
    State,
)
from app.providers import copyleaks as cl
from app.providers.base import ProviderError, ProviderUnavailable, usage
from app.services import Services
from app.text.processing import compute_stats, normalize

log = logging.getLogger("plagix.orchestrator")

MAX_EXPORT_SOURCES = 25
EXPORT_TIMEOUT_SECONDS = 300
CONSENT_MSG = "Not run: consent to send text to external providers was not given."


def _st(module: str, provider: str, state: State, message: str = "") -> ProviderStatus:
    return ProviderStatus(module=module, provider=provider, state=state, message=message)


def prepare_text(raw: str, settings) -> str:
    text = normalize(raw)
    if len(text) > settings.max_text_chars:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"Text exceeds the {settings.max_text_chars:,}-character limit.",
        )
    words = compute_stats(text).words
    if words < settings.min_text_words:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Please provide at least {settings.min_text_words} words (received {words}).",
        )
    return text


def document_info(name: str, text: str) -> DocumentInfo:
    s = compute_stats(text)
    return DocumentInfo(
        name=name,
        words=s.words,
        characters=s.characters,
        characters_no_spaces=s.characters_no_spaces,
        sentences=s.sentences,
        paragraphs=s.paragraphs,
    )


# ============================================================================ entry point


def plagiarism_provider(svc: Services) -> str:
    """Copyleaks when configured (paid, approval required); otherwise free search-based discovery."""
    if svc.copyleaks.availability_problem() is None:
        return "copyleaks"
    free = [n for n, c in (("tavily", svc.tavily), ("openalex", svc.openalex)) if c.availability_problem() is None]
    return "+".join(free) if free else "tavily+openalex"


async def start_analysis(svc: Services, req: AnalyzeRequest) -> Job:
    text = prepare_text(req.text, svc.settings)
    job = await svc.store.create(text, document_info(req.document_name, text))
    consent = req.consent.external_providers
    c = req.checks

    if c.duplicate:
        job.duplication = InternalDuplication(status=_st("duplication", "plagix-local", State.PENDING))
        job.local_similarity = LocalSimilarity(
            status=_st(
                "local_similarity",
                "plagix-local",
                State.PENDING if req.references else State.NOT_REQUESTED,
                "" if req.references else "No reference texts supplied.",
            )
        )
    if c.plagiarism:
        job.plagiarism = PlagiarismResult(status=_st("plagiarism", plagiarism_provider(svc), State.PENDING))
    if c.ai_detection:
        job.ai_detection = AIDetectionResult(status=_st("ai_detection", svc.ai_detector[0], State.PENDING))
    if c.grammar:
        job.grammar = GrammarResult(status=_st("grammar", "plagix-local+languagetool", State.PENDING))
    if c.citations:
        job.citations = CitationResult(status=_st("citations", "plagix-local+crossref", State.PENDING))

    # Independent, parallel modules.
    if c.duplicate:
        svc.spawn(_guard(job, "duplication", run_local(job, [(f"ref{i + 1}", r.title, normalize(r.text)) for i, r in enumerate(req.references)])))
    if c.plagiarism:
        svc.spawn(_guard(job, "plagiarism", run_plagiarism(svc, job, consent)))
    if c.ai_detection:
        svc.spawn(_guard(job, "ai_detection", run_ai(svc, job, consent)))
    if c.grammar:
        svc.spawn(_guard(job, "grammar", run_grammar(svc, job, consent, req.language)))
    if c.citations:
        svc.spawn(_guard(job, "citations", run_citations(svc, job, consent)))
    await asyncio.sleep(0)
    return job


async def _guard(job: Job, module: str, coro) -> None:
    """Last-resort isolation: an unexpected exception marks only this module as failed."""
    try:
        await coro
    except Exception:  # noqa: BLE001
        log.exception("module %s crashed (job %s)", module, job.id)
        for attr in ([module] if module != "duplication" else ["duplication", "local_similarity"]):
            m = getattr(job, attr, None)
            if m is not None and m.status.state == State.PENDING:
                m.status = _st(m.status.module, m.status.provider, State.FAILED, "Internal error during analysis.")


# ============================================================================ modules


async def run_local(job: Job, references: list[tuple[str, str, str]]) -> None:
    dup = await asyncio.to_thread(sim.internal_duplication, job.text)
    job.duplication = InternalDuplication(
        status=_st("duplication", "plagix-local", State.COMPLETED),
        duplication_percent=dup.duplication_percent,
        duplicated_words=dup.duplicated_words,
        pairs=[
            DuplicatePairOut(
                first_start=p.first.start, first_end=p.first.end, second_start=p.second.start, second_end=p.second.end, cosine=p.cosine
            )
            for p in dup.pairs
        ],
    )
    if not references:
        return
    res = await asyncio.to_thread(sim.compare_with_references, job.text, references)
    job.local_similarity = LocalSimilarity(
        status=_st("local_similarity", "plagix-local", State.COMPLETED),
        similarity_percent=res.similarity_percent,
        matched_words=res.matched_words,
        total_words=res.total_words,
        references=[
            LocalReference(
                reference_id=r.reference_id,
                title=r.title,
                document_cosine=r.document_cosine,
                fingerprint_containment=r.fingerprint_containment,
                fingerprint_resemblance=r.fingerprint_resemblance,
                matched_words=r.matched_words,
                passages=[LocalPassage(**p.__dict__) for p in r.passages],
            )
            for r in res.references
        ],
    )


async def run_plagiarism(svc: Services, job: Job, consent: bool) -> None:
    provider = job.plagiarism.status.provider
    if not consent:
        job.plagiarism.status = _st("plagiarism", provider, State.CONSENT_REQUIRED, CONSENT_MSG)
        return
    if provider != "copyleaks":
        await run_source_search(svc, job, provider)
        return
    scan_id = cl.new_scan_id()
    secret = secrets.token_urlsafe(32)
    job.copyleaks_scan_id, job.copyleaks_secret = scan_id, secret
    await svc.store.index_scan(scan_id, job.id)
    try:
        await svc.copyleaks.submit(scan_id, job.text, secret)
    except ProviderUnavailable as e:
        job.plagiarism.status = _st("plagiarism", "copyleaks", State.UNAVAILABLE, str(e))
        return
    except ProviderError as e:
        job.plagiarism.status = _st("plagiarism", "copyleaks", State.FAILED, str(e))
        return
    job.plagiarism.status = _st("plagiarism", "copyleaks", State.PENDING, "Scan submitted; waiting for Copyleaks.")
    svc.spawn(_plagiarism_timeout(job, svc.settings.copyleaks_scan_timeout_seconds))


async def run_source_search(svc: Services, job: Job, provider: str) -> None:
    """Free-first check: Tavily web search + OpenAlex abstracts, compared locally. No invented numbers."""
    problems = [p for p in (svc.tavily.availability_problem(), svc.openalex.availability_problem()) if p]
    if len(problems) == 2:
        job.plagiarism.status = _st(
            "plagiarism", provider, State.UNAVAILABLE,
            "No plagiarism source provider is configured. " + " ".join(problems),
        )
        return
    try:
        outcome, candidates = await asyncio.wait_for(
            srcs.discover(job.text, svc.tavily, svc.openalex, svc.settings),
            timeout=svc.settings.source_search_timeout_seconds * 3,
        )
    except TimeoutError:
        job.plagiarism.status = _st("plagiarism", provider, State.TIMEOUT, "Source searches did not finish in time.")
        return
    if outcome.web_queries_run == 0 and outcome.academic_queries_run == 0:
        state = State.UNAVAILABLE if outcome.web_state == "budget_exhausted" and outcome.academic_state != "failed" else State.FAILED
        if not outcome.queries:
            state, msg = State.FAILED, f"No sentence of at least {srcs.MIN_QUERY_WORDS} words was found to search."
        else:
            msg = " ".join(m for m in outcome.messages if m) or "All source searches failed."
        job.plagiarism.status = _st("plagiarism", provider, state, msg)
        return
    outcome = await asyncio.to_thread(srcs.compare, job.text, outcome, candidates)
    sources, highlights = [], []
    for i, m in enumerate(outcome.sources, 1):
        c = m.candidate
        sid = f"{c.category}-{i}"
        sources.append(
            Source(
                id=sid, category=c.category, title=c.title, url=c.url, introduction=c.snippet or None,
                matched_words=m.matched_words, retrieval="passages_retrieved", provider=c.provider,
                similarity_percent=m.similarity_percent, doi=c.doi, year=c.year, authors=c.authors,
                matches=[SourceMatch(**x.__dict__) for x in m.matches],
            )
        )
        highlights += [HighlightSpan(start=x.doc_start, end=x.doc_end, kind=x.kind, source_id=sid) for x in m.matches]
    total = outcome.total_words or 1
    acad_ran = outcome.academic_queries_run > 0
    msg = " ".join(m for m in outcome.messages if m and "disabled" not in m)
    job.plagiarism = PlagiarismResult(
        status=_st("plagiarism", provider, State.COMPLETED, msg),
        method="search_compare",
        external_similarity_percent=round(100 * outcome.matched_words / total, 2),
        external_similarity_note=(
            "Computed by PLAGIX: share of your words inside passages that also appear in at least one source found by "
            "the searches (exact passages of 8+ words, or near-duplicate sentences with TF-IDF cosine >= 0.80). "
            "Overlaps are counted once. Pages the searches did not return were not compared."
        ),
        identical_words=outcome.identical_words,
        minor_changed_words=outcome.near_duplicate_words,
        related_meaning_words=None,
        total_words_scanned=outcome.total_words,
        academic_similarity_percent=round(100 * outcome.academic_matched_words / total, 2) if acad_ran else None,
        academic_note=(
            "Academic similarity compares your text with titles and abstracts of works returned by OpenAlex. "
            "Full texts of papers are not available, so matches inside paper bodies cannot be detected."
            if acad_ran else "Academic search did not run (OpenAlex not enabled or all searches failed)."
        ),
        sources=sources,
        highlights=sorted(highlights, key=lambda h: h.start),
        coverage=SearchCoverage(
            sentences_total=outcome.sentences_total,
            sentences_queried=len(outcome.queries),
            web_searches=outcome.web_queries_run,
            academic_searches=outcome.academic_queries_run,
            candidates_compared=outcome.candidates_compared,
            web_state=outcome.web_state,
            academic_state=outcome.academic_state,
        ),
    )


async def _plagiarism_timeout(job: Job, seconds: int) -> None:
    await asyncio.sleep(seconds)
    if job.plagiarism and job.plagiarism.status.state == State.PENDING:
        job.plagiarism.status = _st(
            "plagiarism", "copyleaks", State.TIMEOUT, f"No result from Copyleaks within {seconds // 60} minutes."
        )


async def _export_timeout(job: Job) -> None:
    await asyncio.sleep(EXPORT_TIMEOUT_SECONDS)
    job.copyleaks_pending_exports.clear()


async def run_ai(svc: Services, job: Job, consent: bool) -> None:
    name, detector = svc.ai_detector
    if not consent:
        job.ai_detection.status = _st("ai_detection", name, State.CONSENT_REQUIRED, CONSENT_MSG)
        return
    try:
        r = await detector.predict(job.text)
    except ProviderUnavailable as e:
        job.ai_detection.status = _st("ai_detection", name, State.UNAVAILABLE, str(e))
        return
    except ProviderError as e:
        job.ai_detection.status = _st("ai_detection", name, State.FAILED, str(e))
        return
    job.ai_detection = AIDetectionResult(status=_st("ai_detection", name, State.COMPLETED), **r)


async def run_grammar(svc: Services, job: Job, consent: bool, language: str) -> None:
    issues = writing.local_issues(job.text)
    read = writing.readability(job.text)
    state, msg = State.COMPLETED, ""
    if not consent:
        msg = "Spelling and grammar not checked (consent to external providers not given). Local checks only."
    elif not svc.languagetool.configured:
        msg = "Spelling and grammar not checked: LanguageTool is not configured. Local checks only."
    else:
        try:
            issues = (await svc.languagetool.check(job.text, language)) + issues
        except (ProviderError, ProviderUnavailable) as e:
            state, msg = State.FAILED, f"{e} Local checks are shown."
    issues.sort(key=lambda i: i.start)
    job.grammar = GrammarResult(
        status=_st("grammar", "plagix-local+languagetool", state, msg), issues=issues, readability=read
    )


async def run_citations(svc: Services, job: Job, consent: bool) -> None:
    a = await asyncio.to_thread(cit.analyse, job.text)
    cited = {s.lower() for s, _ in a.in_text}
    entries = [
        CitationEntry(
            text=e.text[:600],
            doi=e.doi,
            style_match=e.style_match,
            cited_in_text=(e.first_author.lower() in cited) if (e.first_author and a.in_text) else None,
        )
        for e in a.entries
    ]
    msg = ""
    if a.dois and not consent:
        msg = "DOIs were not verified (consent to external providers not given)."
    elif a.dois:
        # Verify DOIs from entries; plus DOIs appearing only in body text.
        by_doi = {e.doi: e for e in entries if e.doi}
        for doi in a.dois[:25]:
            entry = by_doi.get(doi)
            if entry is None:
                entry = CitationEntry(text=f"DOI in text: {doi}", doi=doi)
                entries.append(entry)
            try:
                meta = await svc.crossref.lookup(doi)
            except ProviderError:
                entry.verification = "failed"
                continue
            if meta is None:
                entry.verification = "not_found"
            else:
                entry.metadata = meta
                authors = [x.lower() for x in meta.get("authors") or []]
                text_l = entry.text.lower()
                ok = (not authors or any(x in text_l for x in authors)) and (
                    not meta.get("year") or str(meta["year"]) in entry.text or entry.text.startswith("DOI in text")
                )
                entry.verification = "verified" if ok else "mismatch"
        if len(a.dois) > 25:
            a.warnings.append("Only the first 25 DOIs were verified.")
    job.citations = CitationResult(
        status=_st("citations", "plagix-local+crossref", State.COMPLETED, msg),
        detected_style=a.detected_style,
        in_text_citations=len(a.in_text),
        references_section_found=a.references_section_found,
        entries=entries,
        dois_found=a.dois,
        warnings=a.warnings,
    )


# ============================================================================ Copyleaks webhooks


def _verify(job: Job | None, header_token: str | None, payload_token: Any = None) -> Job:
    if job is None or not job.copyleaks_secret:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown scan.")
    secret = job.copyleaks_secret.encode()
    if not header_token or not hmac.compare_digest(header_token.encode(), secret):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid webhook token.")
    if payload_token is not None and not hmac.compare_digest(str(payload_token).encode(), secret):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid webhook payload token.")
    return job


async def handle_copyleaks_status(svc: Services, status_name: str, scan_id: str, token: str | None, payload: dict) -> None:
    job = _verify(await svc.store.by_scan(scan_id), token, payload.get("developerPayload") if isinstance(payload, dict) else None)
    if job.plagiarism is None or job.plagiarism.status.state != State.PENDING:
        return  # duplicate / late delivery: idempotent
    if status_name == "completed":
        try:
            r = cl.parse_completed(payload)
        except ProviderError as e:
            job.plagiarism.status = _st("plagiarism", "copyleaks", State.FAILED, str(e))
            return
        if r["credits"] is not None:
            usage.add("copyleaks", "credits", float(r["credits"]))
        sources = r["sources"]
        export_ids = [s.id for s in sources[:MAX_EXPORT_SOURCES]]
        job.plagiarism = PlagiarismResult(
            status=_st("plagiarism", "copyleaks", State.COMPLETED),
            external_similarity_percent=round(r["aggregated_score"], 2),
            identical_words=r["identical_words"],
            minor_changed_words=r["minor_changed_words"],
            related_meaning_words=r["related_meaning_words"],
            total_words_scanned=r["total_words"],
            sources=sources,
        )
        if export_ids:
            for s in sources[:MAX_EXPORT_SOURCES]:
                s.retrieval = "passages_pending"
            job.copyleaks_pending_exports = set(export_ids)
            try:
                await svc.copyleaks.start_export(scan_id, export_ids, job.copyleaks_secret)
                svc.spawn(_export_timeout(job))
            except (ProviderError, ProviderUnavailable):
                job.copyleaks_pending_exports.clear()
                for s in sources:
                    s.retrieval = "summary_only"
                job.warnings.append("Matched passages could not be retrieved from Copyleaks; source list only.")
    elif status_name == "error":
        job.plagiarism.status = _st("plagiarism", "copyleaks", State.FAILED, cl.parse_error(payload))
    elif status_name in ("creditschecked", "indexed"):
        pass  # not used: we only submit action=0 (scan)
    else:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown status.")


async def handle_copyleaks_export_result(svc: Services, scan_id: str, result_id: str, token: str | None, payload: dict) -> None:
    job = _verify(await svc.store.by_scan(scan_id), token)
    if result_id not in job.copyleaks_pending_exports or job.plagiarism is None:
        return
    try:
        spans = cl.parse_export_result(payload, result_id, len(job.text))
    except ProviderError:
        spans = []
    job.plagiarism.highlights.extend(spans)
    for s in job.plagiarism.sources:
        if s.id == result_id:
            s.retrieval = "passages_retrieved"
    job.copyleaks_pending_exports.discard(result_id)


async def handle_copyleaks_export_completed(svc: Services, scan_id: str, token: str | None) -> None:
    job = _verify(await svc.store.by_scan(scan_id), token)
    job.copyleaks_pending_exports.clear()
    if job.plagiarism:
        for s in job.plagiarism.sources:
            if s.retrieval == "passages_pending":
                s.retrieval = "summary_only"


# ============================================================================ report


def build_report(job: Job, include_text: bool = True) -> AnalysisReport:
    statuses = [m.status for m in job.modules()]
    if job.local_similarity is not None and job.local_similarity.status.state == State.NOT_REQUESTED:
        statuses = [s for s in statuses if s.module != "local_similarity"]
    warnings = list(job.warnings)
    incomplete = [s for s in statuses if s.state in (State.FAILED, State.TIMEOUT, State.UNAVAILABLE, State.CONSENT_REQUIRED)]
    if incomplete:
        warnings.insert(0, "Incomplete analysis: " + ", ".join(f"{s.module} ({s.state.value})" for s in incomplete) + ".")
    return AnalysisReport(
        job_id=job.id,
        created_at=job.created_at,
        completed=job.completed and not job.copyleaks_pending_exports,
        expires_at=job.expires_at,
        document=job.document,
        text=job.text if include_text else None,
        plagiarism=job.plagiarism,
        ai_detection=job.ai_detection,
        local_similarity=job.local_similarity,
        duplication=job.duplication,
        grammar=job.grammar,
        citations=job.citations,
        assisted=dict(job.assisted),
        warnings=warnings,
        statuses=statuses,
    )
