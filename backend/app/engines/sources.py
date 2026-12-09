"""Free-first plagiarism check: search-based source discovery + local passage comparison.

1. Pick distinctive sentences spread across the document (never the whole document).
2. Search them on the web (Tavily) and in academic metadata (OpenAlex titles/abstracts).
3. Compare the document locally against every returned page/abstract with the existing
   similarity engine (exact 8-word passages + near-duplicate sentences, TF-IDF cosine >= 0.80).
4. Report only sources with real overlapping passages. Every number is computed from those
   passages; sources the search did not return are never matched, which the report states.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit, urlunsplit

from app.engines import similarity as sim
from app.providers.base import ProviderError, ProviderUnavailable
from app.providers.openalex import OpenAlexClient, Work
from app.providers.tavily import TavilyClient, WebResult
from app.text.processing import split_sentences, tokenize_with_offsets

MIN_QUERY_WORDS = 10
MAX_QUERY_WORDS = 32
MIN_SOURCE_WORDS = 8  # a source must share at least one exact 8-word passage or a near-duplicate sentence
EXCERPT_CHARS = 400
MAX_CANDIDATES = 40
CONCURRENCY = 3
_REFERENCE_LIKE = re.compile(r"https?://|doi\.org|\bdoi:|\(\d{4}\)\.", re.I)


@dataclass
class Candidate:
    key: str
    category: str  # web | academic
    provider: str
    title: str
    url: str | None
    snippet: str
    content: str
    doi: str | None = None
    year: int | None = None
    authors: list[str] = field(default_factory=list)


@dataclass
class SourceMatchOut:
    doc_start: int
    doc_end: int
    kind: str  # identical | minor_changes
    score: float
    words: int
    source_excerpt: str


@dataclass
class MatchedSource:
    candidate: Candidate
    matched_words: int
    similarity_percent: float
    matches: list[SourceMatchOut]


@dataclass
class SearchOutcome:
    total_words: int
    sentences_total: int
    queries: list[str]
    web_queries_run: int = 0
    academic_queries_run: int = 0
    candidates_compared: int = 0
    web_state: str = "not_used"  # completed | failed | unavailable | budget_exhausted | not_used
    academic_state: str = "not_used"
    messages: list[str] = field(default_factory=list)
    sources: list[MatchedSource] = field(default_factory=list)
    matched_words: int = 0
    identical_words: int = 0
    near_duplicate_words: int = 0
    academic_matched_words: int = 0


# ----------------------------------------------------------------------------- query selection


def select_queries(text: str, n: int) -> tuple[list[str], int]:
    """Distinctive sentences spread evenly over the document. Returns (queries, sentence count)."""
    cands = []
    sentences = split_sentences(text)
    for idx, sp in enumerate(sentences):
        words = sp.text.split()
        if len(words) < MIN_QUERY_WORDS or _REFERENCE_LIKE.search(sp.text):
            continue
        distinct = sum(1 for t, _, _ in tokenize_with_offsets(sp.text) if len(t) >= 5)
        cands.append((idx, distinct, " ".join(words[:MAX_QUERY_WORDS])))
    if n <= 0 or not cands:
        return [], len(sentences)
    if len(cands) <= n:
        return [c[2] for c in cands], len(sentences)
    picked = []
    size = len(cands) / n
    for b in range(n):
        bucket = cands[int(b * size) : int((b + 1) * size)] or cands[-1:]
        picked.append(max(bucket, key=lambda c: c[1]))
    seen, out = set(), []
    for c in sorted(picked, key=lambda c: c[0]):
        if c[2] not in seen:
            seen.add(c[2])
            out.append(c[2])
    return out, len(sentences)


def _url_key(url: str) -> str:
    p = urlsplit(url)
    return urlunsplit((p.scheme.lower(), p.netloc.lower().removeprefix("www."), p.path.rstrip("/"), p.query, ""))


# ----------------------------------------------------------------------------- search


async def _gather_limited(coros):
    sem = asyncio.Semaphore(CONCURRENCY)

    async def run(c):
        async with sem:
            try:
                return await c
            except (ProviderError, ProviderUnavailable) as e:
                return e

    return await asyncio.gather(*(run(c) for c in coros))


async def discover(text: str, tavily: TavilyClient, openalex: OpenAlexClient, settings) -> tuple[SearchOutcome, list[Candidate]]:
    n_web = settings.tavily_max_queries_per_check if tavily.availability_problem() is None else 0
    n_acad = settings.openalex_max_queries_per_check if openalex.availability_problem() is None else 0
    queries, n_sent = select_queries(text, max(n_web, n_acad))
    outcome = SearchOutcome(total_words=len(tokenize_with_offsets(text)), sentences_total=n_sent, queries=queries)
    candidates: dict[str, Candidate] = {}

    if tavily.availability_problem() is None:
        remaining = await tavily.remaining_credits()
        web_q = queries[: min(n_web, remaining)]
        if not web_q:
            outcome.web_state = "budget_exhausted"
            outcome.messages.append(
                f"Web search skipped: the monthly Tavily credit limit ({settings.tavily_monthly_credit_limit}) has been reached."
            )
        else:
            if len(web_q) < min(n_web, len(queries)):
                outcome.messages.append("Fewer web searches were run because the monthly Tavily credit limit is nearly reached.")
            results = await _gather_limited([tavily.search(q) for q in web_q])
            ok = [r for r in results if isinstance(r, list)]
            errors = [r for r in results if not isinstance(r, list)]
            outcome.web_queries_run = len(ok)
            outcome.web_state = "completed" if ok else "failed"
            if errors:
                outcome.messages.append(f"{len(errors)} of {len(web_q)} web searches failed: {errors[0]}")
            for res in ok:
                for r in res:
                    _add_web(candidates, r)
    else:
        outcome.web_state = "unavailable"
        outcome.messages.append(tavily.availability_problem() or "")

    if openalex.availability_problem() is None:
        acad_q = queries[:n_acad]
        results = await _gather_limited([openalex.search(q) for q in acad_q])
        ok = [r for r in results if isinstance(r, list)]
        errors = [r for r in results if not isinstance(r, list)]
        outcome.academic_queries_run = len(ok)
        outcome.academic_state = "completed" if ok else ("failed" if acad_q else "not_used")
        if errors:
            outcome.messages.append(f"{len(errors)} of {len(acad_q)} academic searches failed: {errors[0]}")
        for res in ok:
            for w in res:
                _add_work(candidates, w)
    else:
        outcome.academic_state = "unavailable"
        outcome.messages.append(openalex.availability_problem() or "")

    return outcome, list(candidates.values())[:MAX_CANDIDATES]


def _add_web(cands: dict[str, Candidate], r: WebResult) -> None:
    key = "web:" + _url_key(r.url)
    if key in cands or not r.content.strip():
        return
    cands[key] = Candidate(key, "web", "tavily", r.title, r.url, r.snippet, r.content)


def _add_work(cands: dict[str, Candidate], w: Work) -> None:
    key = "doi:" + w.doi.lower() if w.doi else "oa:" + w.openalex_id
    if key in cands or not w.abstract.strip():
        return
    content = f"{w.title}. {w.abstract}"
    cands[key] = Candidate(
        key, "academic", "openalex", w.title, w.url, w.abstract[:500], content, doi=w.doi, year=w.year, authors=w.authors
    )


# ----------------------------------------------------------------------------- comparison


def compare(text: str, outcome: SearchOutcome, candidates: list[Candidate]) -> SearchOutcome:
    outcome.candidates_compared = len(candidates)
    if not candidates:
        return outcome
    refs = [(str(i), c.title, c.content) for i, c in enumerate(candidates)]
    res = sim.compare_with_references(text, refs)
    doc_tok = tokenize_with_offsets(text)
    total = len(doc_tok) or 1
    all_spans, exact_spans, near_spans, acad_spans = [], [], [], []
    for rr in res.references:
        if rr.matched_words < MIN_SOURCE_WORDS:
            continue
        cand = candidates[int(rr.reference_id)]
        matches = [
            SourceMatchOut(
                doc_start=p.doc_start,
                doc_end=p.doc_end,
                kind="identical" if p.kind == "exact" else "minor_changes",
                score=p.score,
                words=p.words,
                source_excerpt=cand.content[p.ref_start : p.ref_end][:EXCERPT_CHARS],
            )
            for p in rr.passages
        ]
        spans = [(p.doc_start, p.doc_end) for p in rr.passages]
        all_spans += spans
        exact_spans += [(p.doc_start, p.doc_end) for p in rr.passages if p.kind == "exact"]
        near_spans += [(p.doc_start, p.doc_end) for p in rr.passages if p.kind != "exact"]
        if cand.category == "academic":
            acad_spans += spans
        outcome.sources.append(
            MatchedSource(cand, rr.matched_words, round(100 * rr.matched_words / total, 2), matches)
        )
    outcome.sources.sort(key=lambda s: s.matched_words, reverse=True)
    words = sim._words_in_spans
    merged_all = sim.merge_spans(all_spans)
    merged_exact = sim.merge_spans(exact_spans)
    outcome.matched_words = words(doc_tok, merged_all)
    outcome.identical_words = words(doc_tok, merged_exact)
    outcome.near_duplicate_words = outcome.matched_words - outcome.identical_words
    outcome.academic_matched_words = words(doc_tok, sim.merge_spans(acad_spans))
    return outcome
