"""Local, deterministic writing checks: readability, long sentences, repeated words."""

from __future__ import annotations

import re

from app.models import GrammarIssue
from app.text.processing import split_sentences

LONG_SENTENCE_WORDS = 40
_WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
_REPEAT = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE)


def count_syllables(word: str) -> int:
    """Heuristic English syllable count (vowel groups, silent-e). Approximate by design."""
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def readability(text: str) -> dict[str, float] | None:
    words = _WORD.findall(text)
    sents = split_sentences(text)
    if len(words) < 30 or not sents:
        return None
    syll = sum(count_syllables(w) for w in words)
    wps = len(words) / len(sents)
    spw = syll / len(words)
    return {
        "flesch_reading_ease": round(206.835 - 1.015 * wps - 84.6 * spw, 1),
        "flesch_kincaid_grade": round(0.39 * wps + 11.8 * spw - 15.59, 1),
        "avg_words_per_sentence": round(wps, 1),
    }


def local_issues(text: str) -> list[GrammarIssue]:
    issues: list[GrammarIssue] = []
    for m in _REPEAT.finditer(text):
        if m.group(1).isdigit():
            continue
        issues.append(
            GrammarIssue(
                start=m.start(),
                end=m.end(),
                message=f"Repeated word: “{m.group(1)}”.",
                category="Repetition",
                rule_id="PLAGIX_REPEATED_WORD",
                replacements=[m.group(1)],
                source="local",
            )
        )
    for s in split_sentences(text):
        n = len(_WORD.findall(s.text))
        if n > LONG_SENTENCE_WORDS:
            issues.append(
                GrammarIssue(
                    start=s.start,
                    end=s.end,
                    message=f"Long sentence ({n} words). Consider splitting it for clarity.",
                    category="Sentence structure",
                    rule_id="PLAGIX_LONG_SENTENCE",
                    source="local",
                )
            )
    return issues
