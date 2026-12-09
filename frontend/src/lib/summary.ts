import type { AnalysisReport, State } from "./types";

export const STATE_LABEL: Record<State, string> = {
  not_requested: "Not requested",
  consent_required: "Not run (no consent)",
  unavailable: "Unavailable",
  pending: "In progress",
  completed: "Completed",
  failed: "Failed",
  timeout: "Timed out",
};

const pct = (v: number | null | undefined) => (v == null ? null : `${v.toFixed(1)}%`);

/** Plain-text summary of *completed* results only. Used for "Copy summary". */
export function buildSummary(r: AnalysisReport): string {
  const lines: string[] = [
    "PLAGIX Plagiarism & AI Detector — analysis summary",
    `Document: ${r.document.name}`,
    `Words: ${r.document.words} · Sentences: ${r.document.sentences}`,
    `Analysed: ${new Date(r.created_at).toISOString().replace("T", " ").slice(0, 16)} UTC`,
    "",
  ];
  const p = r.plagiarism;
  if (p) {
    lines.push(
      p.status.state === "completed"
        ? `External similarity (${p.status.provider}): ${pct(p.external_similarity_percent)} · ${p.sources.length} matching source(s)` +
            (p.academic_similarity_percent != null ? ` · academic (OpenAlex abstracts): ${pct(p.academic_similarity_percent)}` : "")
        : `External plagiarism check: ${STATE_LABEL[p.status.state]}${p.status.message ? ` — ${p.status.message}` : ""}`,
    );
  }
  const a = r.ai_detection;
  if (a) {
    lines.push(
      a.status.state === "completed"
        ? `AI detection (${a.status.provider}): ${a.category}${a.confidence_category ? ` · provider confidence: ${a.confidence_category}` : ""}`
        : `AI detection: ${STATE_LABEL[a.status.state]}${a.status.message ? ` — ${a.status.message}` : ""}`,
    );
  }
  if (r.local_similarity?.status.state === "completed") {
    lines.push(`Similarity to supplied references: ${pct(r.local_similarity.similarity_percent)}`);
  }
  if (r.duplication?.status.state === "completed") {
    lines.push(`Internal duplication: ${pct(r.duplication.duplication_percent)}`);
  }
  if (r.grammar?.status.state === "completed" || r.grammar?.status.state === "failed") {
    lines.push(`Writing issues flagged: ${r.grammar.issues.length}`);
  }
  if (r.citations?.status.state === "completed") {
    lines.push(
      `Citations: style ${r.citations.detected_style ?? "not determined"}, ${r.citations.entries.length} reference entr${r.citations.entries.length === 1 ? "y" : "ies"}`,
    );
  }
  if (r.warnings.length) lines.push("", ...r.warnings.map((w) => `Note: ${w}`));
  lines.push("", "Automated analysis. Similarity is not proof of plagiarism; AI detection is not proof of authorship.");
  return lines.join("\n");
}

export function similarityTone(v: number): "ok" | "warn" | "danger" {
  if (v < 15) return "ok";
  if (v < 40) return "warn";
  return "danger";
}
