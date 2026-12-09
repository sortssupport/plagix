"""Local text-similarity engine.

Scope (stated in every result): this compares the document only against texts the
user supplies, and against itself. It is NOT internet or academic-database plagiarism
detection; that requires an external provider (Copyleaks).

Methods:
- exact passage matching: greedy extension of shared word n-grams (default n=8)
- fingerprints: winnowing over hashed word k-grams (Schleimer et al., 2003)
- TF-IDF cosine similarity: whole-document and sentence-level (near-duplicates)
- internal duplication: near-duplicate sentences repeated within the document
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from app.text.processing import Span, split_sentences, tokenize_with_offsets

EXACT_NGRAM = 8
FINGERPRINT_K = 5
WINNOW_WINDOW = 4
NEAR_DUP_COSINE = 0.80
MIN_SENTENCE_WORDS = 6
MAX_CANDIDATES_PER_NGRAM = 20


# ----------------------------------------------------------------------------- data


@dataclass
class Passage:
    doc_start: int
    doc_end: int
    ref_start: int
    ref_end: int
    words: int
    kind: str  # "exact" | "near_duplicate"
    score: float  # 1.0 for exact, cosine for near-duplicate


@dataclass
class ReferenceResult:
    reference_id: str
    title: str
    document_cosine: float
    fingerprint_containment: float  # share of doc fingerprints found in the reference
    fingerprint_resemblance: float  # Jaccard of fingerprint sets
    matched_words: int
    passages: list[Passage] = field(default_factory=list)


@dataclass
class LocalSimilarityResult:
    total_words: int
    matched_words: int  # union over all references, no double counting
    similarity_percent: float
    references: list[ReferenceResult]
    matched_spans: list[tuple[int, int]]  # merged doc char spans


@dataclass
class DuplicatePair:
    first: Span
    second: Span
    cosine: float


@dataclass
class InternalDuplicationResult:
    total_words: int
    duplicated_words: int
    duplication_percent: float
    pairs: list[DuplicatePair]


# ----------------------------------------------------------------------------- helpers


def _h(tokens: tuple[str, ...]) -> int:
    return int.from_bytes(hashlib.blake2b(" ".join(tokens).encode(), digest_size=8).digest(), "big")


def fingerprints(tokens: list[str], k: int = FINGERPRINT_K, window: int = WINNOW_WINDOW) -> set[int]:
    """Winnowing: select the minimum hash in each window of k-gram hashes."""
    if len(tokens) < k:
        return {_h(tuple(tokens))} if tokens else set()
    hashes = [_h(tuple(tokens[i : i + k])) for i in range(len(tokens) - k + 1)]
    if len(hashes) <= window:
        return {min(hashes)}
    selected: set[int] = set()
    for i in range(len(hashes) - window + 1):
        selected.add(min(hashes[i : i + window]))
    return selected


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


def ngrams(tokens: list[str], n: int) -> list[tuple[str, ...]]:
    return [tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


class TfIdf:
    """Minimal TF-IDF with sublinear tf and smoothed idf, L2-normalised sparse vectors."""

    def __init__(self, corpus: list[list[str]]):
        n = len(corpus)
        df: Counter[str] = Counter()
        for doc in corpus:
            df.update(set(doc))
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1.0 for t, c in df.items()}

    def vector(self, tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        vec = {t: (1 + math.log(c)) * self.idf.get(t, 1.0) for t, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values()))
        return {t: v / norm for t, v in vec.items()} if norm else {}


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(t, 0.0) for t, v in a.items())


def merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for s, e in sorted(spans):
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return merged


def _words_in_spans(offsets: list[tuple[str, int, int]], spans: list[tuple[int, int]]) -> int:
    count, si = 0, 0
    for _, s, e in offsets:
        while si < len(spans) and spans[si][1] <= s:
            si += 1
        if si < len(spans) and spans[si][0] <= s and e <= spans[si][1]:
            count += 1
    return count


def _all_words_covered(
    offsets: list[tuple[str, int, int]], start: int, end: int, spans: list[tuple[int, int]]
) -> bool:
    inside = [(s, e) for _, s, e in offsets if start <= s and e <= end]
    return bool(inside) and all(any(a <= s and e <= b for a, b in spans) for s, e in inside)


def _sentence_tokens(text: str) -> list[tuple[Span, list[str]]]:
    out = []
    for sp in split_sentences(text):
        toks = [t for t, _, _ in tokenize_with_offsets(sp.text)]
        out.append((sp, toks))
    return out


# ----------------------------------------------------------------------------- exact passages


def exact_passages(
    doc: list[tuple[str, int, int]], ref: list[tuple[str, int, int]], n: int = EXACT_NGRAM
) -> list[Passage]:
    if len(doc) < n or len(ref) < n:
        return []
    dt = [t for t, _, _ in doc]
    rt = [t for t, _, _ in ref]
    index: dict[tuple[str, ...], list[int]] = defaultdict(list)
    for j, g in enumerate(ngrams(rt, n)):
        if len(index[g]) < MAX_CANDIDATES_PER_NGRAM:
            index[g].append(j)
    passages: list[Passage] = []
    i = 0
    while i <= len(dt) - n:
        cands = index.get(tuple(dt[i : i + n]))
        if not cands:
            i += 1
            continue
        best_j, best_len = cands[0], 0
        for j in cands:
            length = n
            while i + length < len(dt) and j + length < len(rt) and dt[i + length] == rt[j + length]:
                length += 1
            if length > best_len:
                best_j, best_len = j, length
        passages.append(
            Passage(
                doc_start=doc[i][1],
                doc_end=doc[i + best_len - 1][2],
                ref_start=ref[best_j][1],
                ref_end=ref[best_j + best_len - 1][2],
                words=best_len,
                kind="exact",
                score=1.0,
            )
        )
        i += best_len
    return passages


# ----------------------------------------------------------------------------- near-duplicate sentences


def near_duplicate_sentences(
    doc_sents: list[tuple[Span, list[str]]],
    ref_sents: list[tuple[Span, list[str]]],
    tfidf: TfIdf,
    threshold: float = NEAR_DUP_COSINE,
) -> list[Passage]:
    ref_vecs = []
    postings: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for idx, (_, toks) in enumerate(ref_sents):
        if len(toks) < MIN_SENTENCE_WORDS:
            ref_vecs.append({})
            continue
        vec = tfidf.vector(toks)
        ref_vecs.append(vec)
        for t, w in vec.items():
            postings[t].append((idx, w))
    out: list[Passage] = []
    for sp, toks in doc_sents:
        if len(toks) < MIN_SENTENCE_WORDS:
            continue
        vec = tfidf.vector(toks)
        scores: dict[int, float] = defaultdict(float)
        for t, w in vec.items():
            for idx, rw in postings.get(t, ()):
                scores[idx] += w * rw
        if not scores:
            continue
        best_idx, best = max(scores.items(), key=lambda kv: kv[1])
        if best >= threshold:
            rsp = ref_sents[best_idx][0]
            out.append(
                Passage(sp.start, sp.end, rsp.start, rsp.end, len(toks), "near_duplicate", round(best, 4))
            )
    return out


# ----------------------------------------------------------------------------- public API


def compare_with_references(text: str, references: list[tuple[str, str, str]]) -> LocalSimilarityResult:
    """Compare `text` against user-supplied references: list of (id, title, ref_text)."""
    doc_tok = tokenize_with_offsets(text)
    doc_words = [t for t, _, _ in doc_tok]
    doc_sents = _sentence_tokens(text)
    ref_data = []
    for rid, title, rtext in references:
        rtok = tokenize_with_offsets(rtext)
        ref_data.append((rid, title, rtext, rtok, _sentence_tokens(rtext)))

    sentence_corpus = [toks for _, toks in doc_sents] + [t for r in ref_data for _, t in r[4]]
    sent_tfidf = TfIdf(sentence_corpus or [[]])
    doc_tfidf = TfIdf([doc_words] + [[t for t, _, _ in r[3]] for r in ref_data])
    doc_vec = doc_tfidf.vector(doc_words)
    doc_fp = fingerprints(doc_words)

    results: list[ReferenceResult] = []
    all_spans: list[tuple[int, int]] = []
    for rid, title, _rtext, rtok, rsents in ref_data:
        rwords = [t for t, _, _ in rtok]
        ref_fp = fingerprints(rwords)
        exact = exact_passages(doc_tok, rtok)
        exact_spans = merge_spans([(p.doc_start, p.doc_end) for p in exact])
        near = [
            p
            for p in near_duplicate_sentences(doc_sents, rsents, sent_tfidf)
            # drop near-duplicates whose words are all covered by exact passages already
            if not _all_words_covered(doc_tok, p.doc_start, p.doc_end, exact_spans)
        ]
        passages = sorted(exact + near, key=lambda p: p.doc_start)
        spans = merge_spans([(p.doc_start, p.doc_end) for p in passages])
        all_spans.extend(spans)
        results.append(
            ReferenceResult(
                reference_id=rid,
                title=title,
                document_cosine=round(cosine(doc_vec, doc_tfidf.vector(rwords)), 4),
                fingerprint_containment=round(len(doc_fp & ref_fp) / len(doc_fp), 4) if doc_fp else 0.0,
                fingerprint_resemblance=round(jaccard(doc_fp, ref_fp), 4),
                matched_words=_words_in_spans(doc_tok, spans),
                passages=passages,
            )
        )
    merged = merge_spans(all_spans)
    matched = _words_in_spans(doc_tok, merged)
    total = len(doc_tok)
    return LocalSimilarityResult(
        total_words=total,
        matched_words=matched,
        similarity_percent=round(100 * matched / total, 2) if total else 0.0,
        references=results,
        matched_spans=merged,
    )


def internal_duplication(text: str, threshold: float = NEAR_DUP_COSINE) -> InternalDuplicationResult:
    """Find sentences that repeat (exactly or nearly) earlier sentences of the same document."""
    sents = [(sp, toks) for sp, toks in _sentence_tokens(text) if len(toks) >= MIN_SENTENCE_WORDS]
    tfidf = TfIdf([t for _, t in sents] or [[]])
    vecs = [tfidf.vector(t) for _, t in sents]
    postings: dict[str, list[tuple[int, float]]] = defaultdict(list)
    pairs: list[DuplicatePair] = []
    dup_spans: list[tuple[int, int]] = []
    for i, vec in enumerate(vecs):
        scores: dict[int, float] = defaultdict(float)
        for t, w in vec.items():
            for j, rw in postings.get(t, ()):
                scores[j] += w * rw
        if scores:
            j, best = max(scores.items(), key=lambda kv: kv[1])
            if best >= threshold:
                pairs.append(DuplicatePair(sents[j][0], sents[i][0], round(min(best, 1.0), 4)))
                dup_spans.append((sents[i][0].start, sents[i][0].end))
        for t, w in vec.items():
            postings[t].append((i, w))
    doc_tok = tokenize_with_offsets(text)
    dup_words = _words_in_spans(doc_tok, merge_spans(dup_spans))
    total = len(doc_tok)
    return InternalDuplicationResult(
        total_words=total,
        duplicated_words=dup_words,
        duplication_percent=round(100 * dup_words / total, 2) if total else 0.0,
        pairs=pairs,
    )
