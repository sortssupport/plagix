import { countWords } from "./highlight";
import type {
  AIDetectionResult,
  AnalysisReport,
  Checks,
  CitationEntry,
  CitationResult,
  DocumentInfo,
  GrammarIssue,
  GrammarResult,
  InternalDuplication,
  LocalReference,
  LocalSimilarity,
  ProviderStatus,
} from "./types";

const MAX_CHARS = 150_000;
const MAX_REFERENCE_CHARS = 150_000;
const TOKEN = /[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu;

interface WordToken {
  value: string;
  start: number;
  end: number;
}

interface Sentence {
  text: string;
  start: number;
  end: number;
  words: string[];
}

function status(module: string, message = "Calculated locally in this browser."): ProviderStatus {
  return {
    module,
    provider: "Your browser",
    state: "completed",
    message,
    updated_at: new Date().toISOString(),
  };
}

function tokens(text: string): WordToken[] {
  return [...text.matchAll(TOKEN)].map((match) => ({
    value: match[0].normalize("NFKC").toLocaleLowerCase(),
    start: match.index ?? 0,
    end: (match.index ?? 0) + match[0].length,
  }));
}

function sentences(text: string): Sentence[] {
  const out: Sentence[] = [];
  const re = /[^.!?\n]+(?:[.!?]+|(?=\n|$))/g;
  for (const match of text.matchAll(re)) {
    const raw = match[0];
    const start = match.index ?? 0;
    const leading = raw.search(/\S/);
    if (leading < 0) continue;
    const value = raw.trim();
    const offset = start + leading;
    out.push({ text: value, start: offset, end: offset + value.length, words: tokens(value).map((t) => t.value) });
  }
  return out;
}

function shingles(words: string[], width = 5): Set<string> {
  const values = new Set<string>();
  const size = Math.min(width, words.length);
  if (!size) return values;
  for (let i = 0; i <= words.length - size; i++) values.add(words.slice(i, i + size).join(" "));
  return values;
}

function cosine(a: string[], b: string[]): number {
  if (!a.length || !b.length) return 0;
  const count = (values: string[]) => {
    const map = new Map<string, number>();
    for (const value of values) map.set(value, (map.get(value) ?? 0) + 1);
    return map;
  };
  const left = count(a);
  const right = count(b);
  const vocabulary = new Set([...left.keys(), ...right.keys()]);
  let dot = 0;
  let leftNorm = 0;
  let rightNorm = 0;
  for (const word of vocabulary) {
    const idf = Math.log(3 / (1 + Number(left.has(word)) + Number(right.has(word)))) + 1;
    const l = (left.get(word) ?? 0) * idf;
    const r = (right.get(word) ?? 0) * idf;
    dot += l * r;
    leftNorm += l * l;
    rightNorm += r * r;
  }
  return leftNorm && rightNorm ? dot / Math.sqrt(leftNorm * rightNorm) : 0;
}

function overlap(a: string[], b: string[]): number {
  const left = new Set(a);
  const right = new Set(b);
  if (!left.size || !right.size) return 0;
  let shared = 0;
  for (const word of left) if (right.has(word)) shared++;
  return shared / (left.size + right.size - shared);
}

function makeReference(
  document: string,
  docWords: string[],
  title: string,
  reference: string,
  index: number,
): LocalReference {
  const refWords = tokens(reference).map((t) => t.value);
  const docShingles = shingles(docWords);
  const refShingles = shingles(refWords);
  let shared = 0;
  for (const shingle of docShingles) if (refShingles.has(shingle)) shared++;
  const passages: LocalReference["passages"] = [];
  const refSentences = sentences(reference);
  const referenceIndex = new Map<string, number[]>();
  for (let index = 0; index < refSentences.length; index++) {
    for (const shingle of shingles(refSentences[index].words, 3)) {
      const positions = referenceIndex.get(shingle) ?? [];
      positions.push(index);
      referenceIndex.set(shingle, positions);
    }
  }
  for (const docSentence of sentences(document)) {
    if (docSentence.words.length < 6) continue;
    let best: { sentence: Sentence; score: number } | undefined;
    const candidateIndexes = new Set<number>();
    for (const shingle of shingles(docSentence.words, 3)) {
      for (const index of referenceIndex.get(shingle) ?? []) {
        candidateIndexes.add(index);
        if (candidateIndexes.size >= 300) break;
      }
      if (candidateIndexes.size >= 300) break;
    }
    for (const index of candidateIndexes) {
      const refSentence = refSentences[index];
      if (refSentence.words.length < 6) continue;
      const score = overlap(docSentence.words, refSentence.words);
      if (!best || score > best.score) best = { sentence: refSentence, score };
      if (score === 1) break;
    }
    if (best && best.score >= 0.35) {
      passages.push({
        doc_start: docSentence.start,
        doc_end: docSentence.end,
        ref_start: best.sentence.start,
        ref_end: best.sentence.end,
        words: docSentence.words.length,
        kind: best.score === 1 ? "exact" : "near_duplicate",
        score: best.score,
      });
    }
  }
  const union = new Set([...docShingles, ...refShingles]).size;
  const containment = docShingles.size ? shared / docShingles.size : 0;
  return {
    reference_id: `reference-${index + 1}`,
    title: title.trim() || `Reference ${index + 1}`,
    document_cosine: cosine(docWords, refWords),
    fingerprint_containment: containment,
    fingerprint_resemblance: union ? shared / union : 0,
    matched_words: Math.min(docWords.length, shared * Math.min(5, docWords.length)),
    passages,
  };
}

function issue(start: number, end: number, category: string, message: string): GrammarIssue {
  return { start, end, category, message, rule_id: null, replacements: [], source: "local" };
}

function syllables(word: string): number {
  const normalized = word.toLocaleLowerCase().replace(/(?:e|es|ed)$/u, "");
  const groups = normalized.match(/[aeiouy]+/gu);
  return Math.max(1, groups?.length ?? 0);
}

function readability(text: string, words: WordToken[], parts: Sentence[]) {
  const wordCount = words.length;
  const sentenceCount = Math.max(1, parts.length);
  const syllableCount = words.reduce((sum, word) => sum + syllables(word.value), 0);
  const average = wordCount / sentenceCount;
  const syllablesPerWord = wordCount ? syllableCount / wordCount : 0;
  const ease = wordCount ? 206.835 - 1.015 * average - 84.6 * syllablesPerWord : 0;
  const grade = wordCount ? 0.39 * average + 11.8 * syllablesPerWord - 15.59 : 0;
  const mean = average;
  const variance = parts.length
    ? parts.reduce((sum, sentence) => sum + (sentence.words.length - mean) ** 2, 0) / parts.length
    : 0;
  const quoteCount = (text.match(/"/gu) ?? []).length;
  const repeatedWords = [...text.matchAll(/\b([\p{L}\p{N}]+)\s+\1\b/giu)].length;
  const passiveCount = [...text.matchAll(/\b(?:am|is|are|was|were|be|been|being)\s+[\p{L}\p{N}]+(?:ed|en)\b/giu)].length;
  return {
    flesch_reading_ease: Number(ease.toFixed(1)),
    flesch_kincaid_grade: Number(grade.toFixed(1)),
    avg_words_per_sentence: Number(average.toFixed(1)),
    sentence_length_variation: Number(Math.sqrt(variance).toFixed(1)),
    passive_sentence_count: passiveCount,
    repeated_word_count: repeatedWords,
    quote_mark_count: quoteCount,
  };
}

function writingChecks(text: string, words: WordToken[], parts: Sentence[]): GrammarResult {
  const issues: GrammarIssue[] = [];
  for (const match of text.matchAll(/\b([\p{L}\p{N}]+)\s+\1\b/giu)) {
    const start = match.index ?? 0;
    issues.push(issue(start, start + match[0].length, "Repeated word", "This word appears twice in a row."));
  }
  for (const match of text.matchAll(/\b(?:am|is|are|was|were|be|been|being)\s+[\p{L}\p{N}]+(?:ed|en)\b/giu)) {
    const start = match.index ?? 0;
    issues.push(issue(start, start + match[0].length, "Possible passive voice", "Review whether an active construction would be clearer."));
  }
  for (const part of parts) {
    if (part.words.length > 35) {
      issues.push(issue(part.start, part.end, "Long sentence", "Consider splitting this sentence for easier reading."));
    }
  }
  if ((text.match(/"/gu) ?? []).length % 2 !== 0) {
    const start = text.lastIndexOf('"');
    issues.push(issue(start, text.length, "Unclosed quotation", "Check that this quotation has a closing double quote."));
  }
  for (const match of text.matchAll(/"([^"\n]{25,})"/gu)) {
    const start = match.index ?? 0;
    const before = text.slice(Math.max(0, start - 100), start);
    const after = text.slice(start + match[0].length, start + match[0].length + 100);
    if (!/\([A-Z][\w'-]*(?:\s+et al\.)?,?\s*(?:19|20)\d{2}[^)]*\)|\[[\d,\s-]+\]/u.test(before + after)) {
      issues.push(issue(start, start + match[0].length, "Quote without nearby citation", "Verify the source and add a citation if this wording is quoted."));
    }
  }
  return {
    status: status("grammar", "Heuristic writing checks run locally; review suggestions in context."),
    issues: issues.slice(0, 500),
    readability: readability(text, words, parts),
    local_checks_note: "Readability and writing-pattern checks are approximate English-language heuristics, not proofreading or authorship judgments.",
  };
}

function citations(text: string): CitationResult {
  const sectionMatch = /\b(?:references|works cited|bibliography)\s*:?\s*([\s\S]*)$/i.exec(text);
  const referenceText = sectionMatch?.[1] ?? "";
  const entries = referenceText
    .split(/\n+/u)
    .map((line) => line.trim())
    .filter((line) => line.length > 12)
    .slice(0, 200);
  const citationPattern = /\([A-Z][\p{L}'-]+(?:\s+et al\.)?,?\s*(?:19|20)\d{2}[^)]*\)|\[[\d,\s-]+\]/gu;
  const citationsFound = [...text.matchAll(citationPattern)];
  const dois = [...new Set([...text.matchAll(/\b10\.\d{4,9}\/[-._;()/:A-Z0-9]+\b/giu)].map((match) => match[0].replace(/[.,;]+$/u, "")))];
  const referenceEntries: CitationEntry[] = entries.map((entry) => {
    const author = /([A-Z][\p{L}'-]+)/u.exec(entry)?.[1];
    const year = /(19|20)\d{2}/u.exec(entry)?.[0];
    return {
      text: entry,
      doi: /\b10\.\d{4,9}\/[-._;()/:A-Z0-9]+\b/iu.exec(entry)?.[0] ?? null,
      style_match: { apa: Boolean(author && year), mla: /^[A-Z][\p{L}'-]+,\s/u.test(entry), chicago: Boolean(author && year) },
      verification: "not_checked",
      metadata: null,
      cited_in_text: author ? citationsFound.some((citation) => citation[0].toLocaleLowerCase().includes(author.toLocaleLowerCase())) : null,
    };
  });
  const warnings: string[] = [];
  if (!sectionMatch) warnings.push("No References, Works Cited or Bibliography section was detected.");
  if (!entries.length && sectionMatch) warnings.push("A reference-list heading was found, but no reference entries were detected.");
  if (referenceEntries.some((entry) => entry.cited_in_text === false)) warnings.push("Some listed references have no matching author name in detected in-text citations.");
  if (citationsFound.length && !entries.length) warnings.push("In-text citations were detected without a reference list.");
  if (dois.length) warnings.push("DOIs were identified locally but not resolved or verified against Crossref.");
  return {
    status: status("citations", "Citation patterns and DOI strings are inspected locally; DOI resolution is not performed."),
    detected_style: referenceEntries.some((entry) => entry.style_match.apa) ? "APA-like" : null,
    in_text_citations: citationsFound.length,
    references_section_found: Boolean(sectionMatch),
    entries: referenceEntries,
    dois_found: dois,
    warnings,
    note: "These pattern checks cannot validate citation correctness or resolve DOI records.",
  };
}

function internalDuplicates(parts: Sentence[]): InternalDuplication {
  const pairs: InternalDuplication["pairs"] = [];
  const index = new Map<string, number[]>();
  for (let position = 0; position < parts.length; position++) {
    if (parts[position].words.length < 6) continue;
    for (const shingle of shingles(parts[position].words, 3)) {
      const positions = index.get(shingle) ?? [];
      positions.push(position);
      index.set(shingle, positions);
    }
  }
  for (let i = 0; i < parts.length; i++) {
    if (parts[i].words.length < 6) continue;
    const candidates = new Set<number>();
    for (const shingle of shingles(parts[i].words, 3)) {
      for (const j of index.get(shingle) ?? []) {
        if (j > i) candidates.add(j);
        if (candidates.size >= 300) break;
      }
      if (candidates.size >= 300) break;
    }
    for (const j of candidates) {
      const score = overlap(parts[i].words, parts[j].words);
      if (score >= 0.7) {
        pairs.push({
          first_start: parts[i].start,
          first_end: parts[i].end,
          second_start: parts[j].start,
          second_end: parts[j].end,
          cosine: score,
        });
        if (pairs.length >= 500) break;
      }
    }
    if (pairs.length >= 500) break;
  }
  const duplicatedWords = Math.min(
    countWords(parts.map((part) => part.text).join(" ")),
    pairs.reduce((sum, pair) => sum + countWords(parts.find((part) => part.start === pair.second_start)?.text ?? ""), 0),
  );
  const totalWords = countWords(parts.map((part) => part.text).join(" "));
  return {
    status: status("duplicate"),
    duplication_percent: totalWords ? (100 * Math.min(totalWords, duplicatedWords)) / totalWords : 0,
    duplicated_words: duplicatedWords,
    pairs,
    note: "Repeated or strongly overlapping sentences within this document; this is not an internet search.",
  };
}

function documentInfo(text: string, parts: Sentence[]): DocumentInfo {
  return {
    name: "",
    words: countWords(text),
    characters: text.length,
    characters_no_spaces: text.replace(/\s/gu, "").length,
    sentences: parts.length,
    paragraphs: text.split(/\n\s*\n/u).filter((part) => part.trim()).length,
  };
}

export interface LocalAnalysisInput {
  text: string;
  documentName: string;
  checks: Checks;
  references: { title: string; text: string }[];
}

export function analyzeLocally(input: LocalAnalysisInput): AnalysisReport {
  const text = input.text.trim();
  if (!text) throw new Error("Add some text before running an analysis.");
  if (text.length > MAX_CHARS) throw new Error(`Text must be ${MAX_CHARS.toLocaleString()} characters or fewer.`);
  if (input.references.length > 5) throw new Error("Compare with up to five reference texts.");
  if (input.references.some((reference) => reference.text.length > MAX_REFERENCE_CHARS)) {
    throw new Error(`Each reference must be ${MAX_REFERENCE_CHARS.toLocaleString()} characters or fewer.`);
  }

  const wordTokens = tokens(text);
  const parts = sentences(text);
  const createdAt = new Date().toISOString();
  const id = typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
  const info = documentInfo(text, parts);
  info.name = input.documentName || "Pasted text";
  const refs = input.references
    .filter((reference) => reference.text.trim())
    .map((reference, index) => makeReference(text, wordTokens.map((word) => word.value), reference.title, reference.text, index));
  const totalWords = wordTokens.length;
  const matchedWords = refs.length ? Math.max(...refs.map((reference) => reference.matched_words)) : 0;
  const localSimilarity: LocalSimilarity = {
    status: {
      ...status("local_similarity", refs.length ? "Compared only with reference text you supplied." : "Add at least one reference text to compare."),
      state: refs.length ? "completed" : "unavailable",
    },
    similarity_percent: refs.length && totalWords ? (100 * matchedWords) / totalWords : null,
    matched_words: refs.length ? matchedWords : null,
    total_words: totalWords,
    references: refs,
    note: "N-gram containment and TF-IDF cosine similarity compare only with the references you supplied. This is not an internet-wide plagiarism scan.",
  };
  const checks = input.checks;
  const warnings = [
    "All analysis is performed locally in this browser unless you explicitly configure a remote API.",
    "Similarity measures compare only text you supplied. No internet-wide plagiarism search or reliable AI-authorship detection is performed.",
  ];

  const ai: AIDetectionResult | null = checks.ai_detection
    ? {
        status: {
          ...status("ai_detection", "Not evaluated in private local mode; no AI authorship probability is produced."),
          state: "unavailable",
        },
        category: "No authorship verdict",
        provider_predicted_class: null,
        class_probabilities: null,
        confidence_category: null,
        provider_message: "This browser-only report does not determine whether text was written by AI.",
        model_version: null,
        sentences: [],
        paragraphs: [],
        sentence_level_schema_verified: false,
        limitations: [
          "Text patterns cannot reliably identify who or what wrote a document.",
          "No AI-authorship classifier or probability is provided in local mode.",
        ],
      }
    : null;
  const duplicate = checks.duplicate ? internalDuplicates(parts) : null;
  const grammar = checks.grammar ? writingChecks(text, wordTokens, parts) : null;
  const citation = checks.citations ? citations(text) : null;
  const statuses = [
    ...(checks.plagiarism || checks.duplicate ? [localSimilarity.status] : []),
    ...(duplicate ? [duplicate.status] : []),
    ...(grammar ? [grammar.status] : []),
    ...(citation ? [citation.status] : []),
    ...(ai ? [ai.status] : []),
  ];

  return {
    job_id: id,
    created_at: createdAt,
    completed: true,
    expires_at: createdAt,
    document: info,
    text,
    plagiarism: null,
    ai_detection: ai,
    local_similarity: checks.duplicate || checks.plagiarism ? localSimilarity : null,
    duplication: duplicate,
    grammar,
    citations: citation,
    assisted: {},
    warnings,
    statuses,
  };
}
