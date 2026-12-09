import { describe, expect, it } from "vitest";

import { analyzeLocally } from "./local-analysis";
import type { Checks } from "./types";

const checks: Checks = {
  plagiarism: true,
  ai_detection: true,
  duplicate: true,
  grammar: true,
  citations: true,
};

describe("analyzeLocally", () => {
  it("finds matching reference passages and repeated sentences without an authorship verdict", () => {
    const sentence = "Curious writers examine useful evidence and explain their careful reasoning with clear examples for other readers.";
    const report = analyzeLocally({
      text: `${sentence} ${sentence}`,
      documentName: "essay.txt",
      checks,
      references: [{ title: "Source text", text: sentence }],
    });

    expect(report.local_similarity?.similarity_percent).toBeGreaterThan(0);
    expect(report.local_similarity?.references[0].passages[0].kind).toBe("exact");
    expect(report.duplication?.pairs).toHaveLength(1);
    expect(report.ai_detection?.category).toBe("No authorship verdict");
    expect(report.ai_detection?.class_probabilities).toBeNull();
  });

  it("does not show a zero similarity score when no reference was supplied", () => {
    const report = analyzeLocally({
      text: "A curious writer explains useful evidence with examples for other readers.",
      documentName: "note.txt",
      checks,
      references: [],
    });

    expect(report.local_similarity?.similarity_percent).toBeNull();
    expect(report.local_similarity?.status.state).toBe("unavailable");
  });

  it("rejects empty and over-limit text", () => {
    expect(() => analyzeLocally({ text: "  ", documentName: "empty", checks, references: [] })).toThrow(/Add some text/u);
    expect(() =>
      analyzeLocally({ text: "x".repeat(150_001), documentName: "large", checks, references: [] }),
    ).toThrow(/150,000/u);
  });
});
