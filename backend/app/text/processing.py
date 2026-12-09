"""Text normalization, segmentation and statistics.

Spans are character offsets into the *normalized display text* (output of `normalize`),
which is the text the frontend highlights.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_WS_RE = re.compile(r"[ \t\f\v ]+")
_MULTI_NL_RE = re.compile(r"\n{3,}")
_WORD_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
# Common abbreviations that should not end a sentence.
_ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "etc", "e.g", "i.e", "fig",
    "no", "vol", "pp", "al", "inc", "ltd", "co", "jan", "feb", "mar", "apr", "jun", "jul",
    "aug", "sep", "sept", "oct", "nov", "dec", "approx", "cf", "ed", "eds",
}
_SENT_END_RE = re.compile(r"[.!?…]+[\"'”’)\]]*(?=\s+|$)")


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class DocumentStats:
    words: int
    characters: int
    characters_no_spaces: int
    sentences: int
    paragraphs: int


def normalize(text: str) -> str:
    """Display normalization: NFC, unify newlines, collapse runs of spaces, strip control chars."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(ch for ch in text if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    text = "\n".join(_WS_RE.sub(" ", line).strip() for line in text.split("\n"))
    text = _MULTI_NL_RE.sub("\n\n", text)
    return text.strip()


def normalize_for_matching(text: str) -> str:
    """Aggressive normalization for comparison: casefold, unify quotes/dashes, strip accents."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return text.casefold()


def tokenize(text: str) -> list[str]:
    """Word tokens of the matching-normalized text."""
    return _WORD_RE.findall(normalize_for_matching(text))


def tokenize_with_offsets(text: str) -> list[tuple[str, int, int]]:
    """Word tokens with character offsets into `text` (offsets stable: NFKD applied per token)."""
    return [(normalize_for_matching(m.group()), m.start(), m.end()) for m in _WORD_RE.finditer(text)]


def split_paragraphs(text: str) -> list[Span]:
    spans: list[Span] = []
    for m in re.finditer(r"[^\n]+(?:\n(?!\n)[^\n]+)*", text):
        chunk = m.group()
        if chunk.strip():
            spans.append(Span(m.start(), m.end(), chunk))
    return spans


def split_sentences(text: str) -> list[Span]:
    spans: list[Span] = []
    for para in split_paragraphs(text):
        start = 0
        body = para.text
        for m in _SENT_END_RE.finditer(body):
            end = m.end()
            # Skip abbreviation / initial / decimal boundaries.
            preceding = body[start:m.start()].split()
            last_word = preceding[-1].lower().rstrip(".") if preceding else ""
            if m.group().startswith(".") and (
                last_word in _ABBREVIATIONS or (len(last_word) == 1 and last_word.isalpha())
            ):
                continue
            nxt = body[end:].lstrip()
            if nxt and nxt[0].islower():
                continue
            _add_sentence(spans, para.start, body, start, end)
            start = end
        if start < len(body):
            _add_sentence(spans, para.start, body, start, len(body))
    return spans


def _add_sentence(spans: list[Span], offset: int, body: str, start: int, end: int) -> None:
    segment = body[start:end]
    lead = len(segment) - len(segment.lstrip())
    segment = segment.strip()
    if segment:
        s = offset + start + lead
        spans.append(Span(s, s + len(segment), segment))


def compute_stats(text: str) -> DocumentStats:
    return DocumentStats(
        words=len(_WORD_RE.findall(text)),
        characters=len(text),
        characters_no_spaces=sum(1 for ch in text if not ch.isspace()),
        sentences=len(split_sentences(text)),
        paragraphs=len(split_paragraphs(text)),
    )
