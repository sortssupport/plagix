import { describe, expect, it } from "vitest";

import { buildSummary } from "./summary";
import type { AnalysisReport, ProviderStatus } from "./types";

const st = (module: string, state: ProviderStatus["state"], message = ""): ProviderStatus => ({
  module,
  provider: "p",
  state,
  message,
  updated_at: "2026-12-09T00:00:00Z",
});

const base: AnalysisReport = {
  job_id: "a".repeat(32),
  created_at: "2026-12-09T10:00:00Z",
  completed: true,
  expires_at: "2026-12-09T11:00:00Z",
  document: { name: "essay.docx", words: 100, characters: 600, characters_no_spaces: 500, sentences: 6, paragraphs: 2 },
  text: "x",
  plagiarism: null,
  ai_detection: null,
  local_similarity: null,
  duplication: null,
  grammar: null,
  citations: null,
  assisted: {},
  warnings: [],
  statuses: [],
};

describe("buildSummary", () => {
  it("never shows a score for modules that did not complete", () => {
    const r: AnalysisReport = {
      ...base,
      plagiarism: {
        status: st("plagiarism", "unavailable", "Copyleaks credentials are not configured."),
        external_similarity_percent: null,
        external_similarity_note: "",
        identical_words: null,
        minor_changed_words: null,
        related_meaning_words: null,
        total_words_scanned: null,
        academic_similarity_percent: null,
        academic_note: "",
        sources: [],
        highlights: [],
      },
    };
    const s = buildSummary(r);
    expect(s).toContain("External plagiarism check: Unavailable — Copyleaks credentials are not configured.");
    expect(s).not.toMatch(/External similarity.*%/);
  });

  it("includes completed scores and the disclaimer", () => {
    const r: AnalysisReport = {
      ...base,
      duplication: { status: st("duplication", "completed"), duplication_percent: 12.5, duplicated_words: 5, pairs: [], note: "" },
    };
    const s = buildSummary(r);
    expect(s).toContain("Internal duplication: 12.5%");
    expect(s).toContain("not proof of authorship");
  });
});
