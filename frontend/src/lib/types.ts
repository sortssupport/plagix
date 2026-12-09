// Mirrors backend/app/models.py. Keep in sync.

export type State =
  | "not_requested"
  | "consent_required"
  | "unavailable"
  | "pending"
  | "completed"
  | "failed"
  | "timeout";

export interface ProviderStatus {
  module: string;
  provider: string;
  state: State;
  message: string;
  updated_at: string;
}

export interface DocumentInfo {
  name: string;
  words: number;
  characters: number;
  characters_no_spaces: number;
  sentences: number;
  paragraphs: number;
}

export interface HighlightSpan {
  start: number;
  end: number;
  kind: string;
  source_id: string | null;
}

export interface SourceMatch {
  doc_start: number;
  doc_end: number;
  kind: "identical" | "minor_changes";
  score: number;
  words: number;
  source_excerpt: string;
}

export interface Source {
  id: string;
  category: "web" | "academic" | "copyleaks_database" | "batch" | "repository";
  title: string;
  url: string | null;
  introduction: string | null;
  matched_words: number;
  retrieval: "passages_retrieved" | "passages_pending" | "summary_only";
  provider?: string | null;
  similarity_percent?: number | null;
  doi?: string | null;
  year?: number | null;
  authors?: string[];
  matches?: SourceMatch[];
}

export interface SearchCoverage {
  sentences_total: number;
  sentences_queried: number;
  web_searches: number;
  academic_searches: number;
  candidates_compared: number;
  web_state: string;
  academic_state: string;
  note: string;
}

export interface PlagiarismResult {
  status: ProviderStatus;
  external_similarity_percent: number | null;
  external_similarity_note: string;
  identical_words: number | null;
  minor_changed_words: number | null;
  related_meaning_words: number | null;
  total_words_scanned: number | null;
  academic_similarity_percent: number | null;
  academic_note: string;
  sources: Source[];
  highlights: HighlightSpan[];
  method?: "provider" | "search_compare";
  coverage?: SearchCoverage | null;
}

export interface AISentence {
  text: string;
  start: number | null;
  end: number | null;
  generated_prob: number | null;
  highlighted_as_ai: boolean | null;
}

export interface AIDetectionResult {
  status: ProviderStatus;
  category: string | null;
  provider_predicted_class: string | null;
  class_probabilities: Record<string, number> | null;
  confidence_category: string | null;
  provider_message: string | null;
  model_version: string | null;
  sentences: AISentence[];
  paragraphs: { start_sentence_index: number; num_sentences: number; completely_generated_prob: number | null }[];
  sentence_level_schema_verified: boolean;
  limitations: string[];
}

export interface LocalPassage {
  doc_start: number;
  doc_end: number;
  ref_start: number;
  ref_end: number;
  words: number;
  kind: "exact" | "near_duplicate";
  score: number;
}

export interface LocalReference {
  reference_id: string;
  title: string;
  document_cosine: number;
  fingerprint_containment: number;
  fingerprint_resemblance: number;
  matched_words: number;
  passages: LocalPassage[];
}

export interface LocalSimilarity {
  status: ProviderStatus;
  similarity_percent: number | null;
  matched_words: number | null;
  total_words: number | null;
  references: LocalReference[];
  note: string;
}

export interface InternalDuplication {
  status: ProviderStatus;
  duplication_percent: number | null;
  duplicated_words: number | null;
  pairs: { first_start: number; first_end: number; second_start: number; second_end: number; cosine: number }[];
  note: string;
}

export interface GrammarIssue {
  start: number;
  end: number;
  message: string;
  category: string;
  rule_id: string | null;
  replacements: string[];
  source: "languagetool" | "local";
}

export interface GrammarResult {
  status: ProviderStatus;
  issues: GrammarIssue[];
  readability: Record<string, number> | null;
  local_checks_note: string;
}

export interface CitationEntry {
  text: string;
  doi: string | null;
  style_match: Record<string, boolean>;
  verification: "verified" | "not_found" | "mismatch" | "not_checked" | "failed";
  metadata: { title?: string; authors?: string[]; year?: number; container?: string } | null;
  cited_in_text: boolean | null;
}

export interface CitationResult {
  status: ProviderStatus;
  detected_style: string | null;
  in_text_citations: number;
  references_section_found: boolean;
  entries: CitationEntry[];
  dois_found: string[];
  warnings: string[];
  note: string;
}

export type AssistFeature = "findings" | "matches" | "academic" | "writing" | "improvements" | "report_summary";

/** AI-assisted explanation (Groq). Never an AI-detection result or a score. */
export interface AssistedText {
  feature: AssistFeature;
  state: "completed" | "disabled" | "unavailable" | "consent_required" | "not_applicable" | "failed";
  provider: string;
  label: string;
  text: string | null;
  model: string | null;
  message: string;
  warnings: string[];
  excerpt_words_sent: number;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  generated_at: string;
}

export interface GroqStatus {
  provider: string;
  enabled: boolean;
  configured: boolean;
  model: string | null;
  model_available: boolean | null;
  ok: boolean | null;
  detail: string;
  rate_limit: Record<string, string> | null;
}

export interface AnalysisReport {
  job_id: string;
  created_at: string;
  completed: boolean;
  expires_at: string;
  document: DocumentInfo;
  text: string | null;
  plagiarism: PlagiarismResult | null;
  ai_detection: AIDetectionResult | null;
  local_similarity: LocalSimilarity | null;
  duplication: InternalDuplication | null;
  grammar: GrammarResult | null;
  citations: CitationResult | null;
  assisted: Partial<Record<AssistFeature, AssistedText>>;
  warnings: string[];
  statuses: ProviderStatus[];
}

export interface Checks {
  plagiarism: boolean;
  ai_detection: boolean;
  duplicate: boolean;
  grammar: boolean;
  citations: boolean;
}

export interface ExtractResponse {
  filename: string;
  detected_type: "pdf" | "docx" | "txt";
  pages: number | null;
  needs_ocr: boolean;
  ocr_available: boolean;
  warnings: string[];
  text: string;
  stats: { words: number; characters: number; sentences: number; paragraphs: number };
}
