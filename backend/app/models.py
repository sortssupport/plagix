"""Unified API schema. Every score carries its provider and a description of what it measures.

A module whose provider did not complete has `status.state != "completed"` and *no* score
fields populated: values are never substituted or estimated.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(UTC)


class State(StrEnum):
    NOT_REQUESTED = "not_requested"
    CONSENT_REQUIRED = "consent_required"
    UNAVAILABLE = "unavailable"  # not configured / not implemented
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


class ProviderStatus(BaseModel):
    module: str
    provider: str
    state: State
    message: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


# ----------------------------------------------------------------------------- requests


class ReferenceText(BaseModel):
    title: str = Field(default="Reference", max_length=200)
    text: str = Field(min_length=1, max_length=150_000)


class Checks(BaseModel):
    plagiarism: bool = True
    ai_detection: bool = True
    duplicate: bool = True
    grammar: bool = False
    citations: bool = True


class Consent(BaseModel):
    external_providers: bool = False  # user agreed to send text to the listed third parties


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1)
    document_name: str = Field(default="Pasted text", max_length=255)
    references: list[ReferenceText] = Field(default_factory=list, max_length=5)
    checks: Checks = Field(default_factory=Checks)
    consent: Consent = Field(default_factory=Consent)
    turnstile_token: str | None = Field(default=None, max_length=4096)
    language: str = Field(default="auto", max_length=16)


class TextOnlyRequest(BaseModel):
    text: str = Field(min_length=1)
    consent: Consent = Field(default_factory=Consent)
    turnstile_token: str | None = Field(default=None, max_length=4096)
    language: str = Field(default="auto", max_length=16)


class DuplicateRequest(BaseModel):
    text: str = Field(min_length=1)
    references: list[ReferenceText] = Field(default_factory=list, max_length=5)


# ----------------------------------------------------------------------------- results


class DocumentInfo(BaseModel):
    name: str
    words: int
    characters: int
    characters_no_spaces: int
    sentences: int
    paragraphs: int


class HighlightSpan(BaseModel):
    start: int
    end: int
    kind: str  # identical | minor_changes | related_meaning | exact | near_duplicate | duplicate
    source_id: str | None = None


class SourceMatch(BaseModel):
    """One matched passage: where it is in the document and the matching text in the source."""

    doc_start: int
    doc_end: int
    kind: str  # identical (exact 8+ word passage) | minor_changes (near-duplicate sentence)
    score: float  # 1.0 for identical, TF-IDF cosine for near-duplicates
    words: int
    source_excerpt: str


class Source(BaseModel):
    id: str
    category: str  # web | academic | copyleaks_database | batch | repository
    title: str
    url: str | None = None
    introduction: str | None = None
    matched_words: int
    retrieval: str  # "passages_retrieved" | "passages_pending" | "summary_only"
    provider: str | None = None  # copyleaks | tavily | openalex
    similarity_percent: float | None = None  # share of the document's words matching this source
    doi: str | None = None
    year: int | None = None
    authors: list[str] = Field(default_factory=list)
    matches: list[SourceMatch] = Field(default_factory=list)


class SearchCoverage(BaseModel):
    """What the search-based check actually covered. Unsearched content can never be matched."""

    sentences_total: int
    sentences_queried: int
    web_searches: int
    academic_searches: int
    candidates_compared: int
    web_state: str
    academic_state: str
    note: str = (
        "PLAGIX searched a sample of distinctive sentences, then compared your full text with every page and "
        "abstract returned. Sources the searches did not return were not checked, so a low score is not proof of originality."
    )


class PlagiarismResult(BaseModel):
    status: ProviderStatus
    external_similarity_percent: float | None = None
    external_similarity_note: str = (
        "Provider-reported aggregated score: share of the document's words matching any scanned "
        "source (identical, minor changes and related meaning combined). Overlaps are counted once."
    )
    identical_words: int | None = None
    minor_changed_words: int | None = None
    related_meaning_words: int | None = None
    total_words_scanned: int | None = None
    academic_similarity_percent: float | None = None
    academic_note: str = (
        "Academic-database similarity is only available when the provider subscription includes "
        "academic repositories. It is not computed from web results."
    )
    sources: list[Source] = Field(default_factory=list)
    highlights: list[HighlightSpan] = Field(default_factory=list)
    method: str = "provider"  # provider (Copyleaks) | search_compare (Tavily/OpenAlex + local comparison)
    coverage: SearchCoverage | None = None


class AISentence(BaseModel):
    text: str
    start: int | None = None
    end: int | None = None
    generated_prob: float | None = None
    highlighted_as_ai: bool | None = None


class AIParagraph(BaseModel):
    start_sentence_index: int
    num_sentences: int
    completely_generated_prob: float | None = None


class AIDetectionResult(BaseModel):
    status: ProviderStatus
    category: str | None = None  # see ai.CATEGORY_*
    provider_predicted_class: str | None = None
    class_probabilities: dict[str, float] | None = None
    confidence_category: str | None = None
    provider_message: str | None = None
    model_version: str | None = None
    sentences: list[AISentence] = Field(default_factory=list)
    paragraphs: list[AIParagraph] = Field(default_factory=list)
    sentence_level_schema_verified: bool = False
    limitations: list[str] = Field(
        default_factory=lambda: [
            "AI detection produces a probability estimate, not proof of authorship.",
            "Human writing can be classified as AI-like (false positive), and AI text can evade detection.",
            "Short texts, heavily edited text, non-native writing and formulaic genres reduce reliability.",
            "Do not make academic or disciplinary decisions based on this result alone.",
        ]
    )


class LocalPassage(BaseModel):
    doc_start: int
    doc_end: int
    ref_start: int
    ref_end: int
    words: int
    kind: str
    score: float


class LocalReference(BaseModel):
    reference_id: str
    title: str
    document_cosine: float
    fingerprint_containment: float
    fingerprint_resemblance: float
    matched_words: int
    passages: list[LocalPassage]


class LocalSimilarity(BaseModel):
    status: ProviderStatus
    similarity_percent: float | None = None
    matched_words: int | None = None
    total_words: int | None = None
    references: list[LocalReference] = Field(default_factory=list)
    note: str = (
        "Compares the document only against reference texts you supplied (exact 8-word passages and "
        "near-duplicate sentences, TF-IDF cosine >= 0.80). This is not an internet plagiarism check."
    )


class DuplicatePairOut(BaseModel):
    first_start: int
    first_end: int
    second_start: int
    second_end: int
    cosine: float


class InternalDuplication(BaseModel):
    status: ProviderStatus
    duplication_percent: float | None = None
    duplicated_words: int | None = None
    pairs: list[DuplicatePairOut] = Field(default_factory=list)
    note: str = (
        "Share of words in sentences that repeat an earlier sentence of the same document "
        "(TF-IDF cosine >= 0.80)."
    )


class GrammarIssue(BaseModel):
    start: int
    end: int
    message: str
    category: str
    rule_id: str | None = None
    replacements: list[str] = Field(default_factory=list)
    source: str  # languagetool | local


class GrammarResult(BaseModel):
    status: ProviderStatus
    issues: list[GrammarIssue] = Field(default_factory=list)
    readability: dict[str, float] | None = None
    local_checks_note: str = (
        "Readability (Flesch reading ease, an approximate formula), long sentences and repeated "
        "words are computed locally. Spelling and grammar come from LanguageTool when configured."
    )


class CitationEntry(BaseModel):
    text: str
    doi: str | None = None
    style_match: dict[str, bool] = Field(default_factory=dict)
    verification: str = "not_checked"  # verified | not_found | mismatch | not_checked | failed
    metadata: dict | None = None
    cited_in_text: bool | None = None


class CitationResult(BaseModel):
    status: ProviderStatus
    detected_style: str | None = None
    in_text_citations: int = 0
    references_section_found: bool = False
    entries: list[CitationEntry] = Field(default_factory=list)
    dois_found: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    note: str = (
        "Basic pattern checks for APA, MLA and Chicago author-date. They do not guarantee that a "
        "citation is complete or correctly formatted. DOIs are verified against Crossref when consent is given."
    )


class AssistConsent(BaseModel):
    send_excerpts_to_groq: bool = False


class AssistRequest(BaseModel):
    job_id: str = Field(min_length=32, max_length=32, pattern=r"^[0-9a-f]{32}$")
    feature: str = Field(default="findings", pattern=r"^(findings|matches|academic|writing|improvements)$")
    consent: AssistConsent = Field(default_factory=AssistConsent)


class SummarizeRequest(BaseModel):
    job_id: str = Field(min_length=32, max_length=32, pattern=r"^[0-9a-f]{32}$")
    consent: AssistConsent = Field(default_factory=AssistConsent)


class AssistedText(BaseModel):
    """AI-assisted explanation. NOT an AI-detection result and never a score."""

    feature: str
    state: str  # completed | disabled | unavailable | consent_required | not_applicable | failed
    provider: str = "groq"
    label: str = "AI-assisted analysis (generated by a language model; may contain errors; not an AI-authorship detector)"
    text: str | None = None
    model: str | None = None
    message: str = ""
    warnings: list[str] = Field(default_factory=list)
    excerpt_words_sent: int = 0
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    generated_at: datetime = Field(default_factory=utcnow)


class AnalysisReport(BaseModel):
    job_id: str
    created_at: datetime
    completed: bool
    expires_at: datetime
    document: DocumentInfo
    text: str | None = None  # returned to the requesting client for highlighting; never logged
    plagiarism: PlagiarismResult | None = None
    ai_detection: AIDetectionResult | None = None
    local_similarity: LocalSimilarity | None = None
    duplication: InternalDuplication | None = None
    grammar: GrammarResult | None = None
    citations: CitationResult | None = None
    assisted: dict[str, AssistedText] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    statuses: list[ProviderStatus] = Field(default_factory=list)
