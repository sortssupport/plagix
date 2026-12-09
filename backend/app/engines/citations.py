"""Basic citation analysis: DOI detection, reference-section parsing, APA/MLA/Chicago pattern checks.

These are *pattern checks*, not full style validation. Results say so explicitly.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)
REF_HEADING_RE = re.compile(
    r"^\s*(references|reference list|bibliography|works cited|literature cited|sources)\s*:?\s*$",
    re.IGNORECASE | re.MULTILINE,
)

_NAME = r"[A-Z][A-Za-z'’\-]+"
# In-text patterns
APA_INTEXT = re.compile(rf"\(({_NAME})(?: (?:et al\.|&|and) ?(?:{_NAME})?)?,? (\d{{4}}[a-z]?|n\.d\.)(?:, p{{1,2}}\. ?\d+(?:[–-]\d+)?)?\)")
APA_NARRATIVE = re.compile(rf"\b({_NAME})(?: et al\.| (?:&|and) {_NAME})? \((\d{{4}}[a-z]?)\)")
MLA_INTEXT = re.compile(rf"\(({_NAME})(?: (?:et al\.|and {_NAME}))? (\d{{1,4}}(?:[–-]\d+)?)\)")
CHICAGO_INTEXT = re.compile(rf"\(({_NAME})(?: (?:et al\.|and {_NAME}))? (\d{{4}}[a-z]?), (\d+(?:[–-]\d+)?)\)")

# Reference-entry patterns
APA_ENTRY = re.compile(rf"^{_NAME}, (?:[A-Z]\.\s?)+.*?\((\d{{4}}[a-z]?|n\.d\.)(?:, [A-Za-z]+(?: \d+)?)?\)\.")
MLA_ENTRY = re.compile(rf"^{_NAME}, [A-Z][a-z]+.*?\.\s.+?(?:\d{{4}})\.?\s*$")
CHICAGO_ENTRY = re.compile(rf"^{_NAME}, [A-Z][a-z]+.*?\.\s(\d{{4}}[a-z]?)\.\s")


@dataclass
class ParsedEntry:
    text: str
    doi: str | None
    style_match: dict[str, bool]
    first_author: str | None


@dataclass
class CitationAnalysis:
    references_section_found: bool
    entries: list[ParsedEntry]
    in_text: list[tuple[str, str]]  # (surname, year-or-page)
    detected_style: str | None
    dois: list[str]
    warnings: list[str] = field(default_factory=list)


def clean_doi(raw: str) -> str:
    return raw.rstrip(".,;:)]}'\"").lower()


def find_dois(text: str) -> list[str]:
    seen: dict[str, None] = {}
    for m in DOI_RE.finditer(text):
        seen.setdefault(clean_doi(m.group(1)), None)
    return list(seen)


def split_reference_section(text: str) -> tuple[str, list[str]] | None:
    matches = list(REF_HEADING_RE.finditer(text))
    if not matches:
        return None
    m = matches[-1]
    body, section = text[: m.start()], text[m.end() :]
    # Entries are paragraphs; if the section is one block, fall back to lines.
    entries = [e.strip().replace("\n", " ") for e in re.split(r"\n\s*\n", section) if e.strip()]
    if len(entries) <= 1:
        entries = [ln.strip() for ln in section.splitlines() if ln.strip()]
    entries = [re.sub(r"^\s*(\[\d+\]|\d+\.)\s*", "", e) for e in entries]
    return body, [e for e in entries if len(e) > 15]


def analyse(text: str) -> CitationAnalysis:
    split = split_reference_section(text)
    body, raw_entries = split if split else (text, [])

    in_text: list[tuple[str, str]] = []
    counts = {"APA": 0, "MLA": 0, "Chicago": 0}
    for m in CHICAGO_INTEXT.finditer(body):
        counts["Chicago"] += 1
        in_text.append((m.group(1), m.group(2)))
    for m in APA_INTEXT.finditer(body):
        counts["APA"] += 1
        in_text.append((m.group(1), m.group(2)))
    for m in APA_NARRATIVE.finditer(body):
        counts["APA"] += 1
        in_text.append((m.group(1), m.group(2)))
    for m in MLA_INTEXT.finditer(body):
        if not re.fullmatch(r"\d{4}", m.group(2)):  # 4-digit = year -> not MLA page
            counts["MLA"] += 1
            in_text.append((m.group(1), m.group(2)))

    entries: list[ParsedEntry] = []
    entry_counts = {"APA": 0, "MLA": 0, "Chicago": 0}
    for e in raw_entries:
        dm = DOI_RE.search(e)
        sm = {
            "APA": bool(APA_ENTRY.search(e)),
            "MLA": bool(MLA_ENTRY.search(e)),
            "Chicago": bool(CHICAGO_ENTRY.search(e)),
        }
        for k, v in sm.items():
            entry_counts[k] += int(v)
        am = re.match(rf"^({_NAME})", e)
        entries.append(ParsedEntry(e, clean_doi(dm.group(1)) if dm else None, sm, am.group(1) if am else None))

    total = {k: counts[k] * 2 + entry_counts[k] for k in counts}
    detected = max(total, key=total.get) if any(total.values()) else None

    warnings: list[str] = []
    if in_text and not split:
        warnings.append("In-text citations were found but no references/bibliography section was detected.")
    if split and not raw_entries:
        warnings.append("A references heading was found but no entries could be parsed under it.")
    if detected:
        mismatched = [e for e in entries if not e.style_match.get(detected)]
        if mismatched:
            warnings.append(f"{len(mismatched)} reference entr{'y does' if len(mismatched) == 1 else 'ies do'} not match basic {detected} patterns.")
    surnames = {e.first_author.lower() for e in entries if e.first_author}
    if entries:
        missing = sorted({s for s, _ in in_text if s.lower() not in surnames})
        if missing:
            warnings.append("Cited in text but not found in references: " + ", ".join(missing[:10]))
        cited = {s.lower() for s, _ in in_text}
        uncited = [e.first_author for e in entries if e.first_author and e.first_author.lower() not in cited]
        if in_text and uncited:
            warnings.append("Listed in references but not cited in text: " + ", ".join(uncited[:10]))

    return CitationAnalysis(
        references_section_found=bool(split),
        entries=entries,
        in_text=in_text,
        detected_style=detected,
        dois=find_dois(text),
        warnings=warnings,
    )
