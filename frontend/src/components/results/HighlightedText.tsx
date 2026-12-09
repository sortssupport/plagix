"use client";

import { useMemo, useState } from "react";

import { primaryKind, segment, type Mark } from "@/lib/highlight";
import type { AnalysisReport } from "@/lib/types";

import { cx } from "../ui";

interface Layer {
  id: string;
  label: string;
  swatch: string;
  marks: Mark[];
}

function buildLayers(r: AnalysisReport): Layer[] {
  const layers: Layer[] = [];
  const p = r.plagiarism;
  if (p?.status.state === "completed" && p.highlights.length) {
    const titles = new Map(p.sources.map((s) => [s.id, s.title]));
    layers.push({
      id: "plagiarism",
      label: "Web matches",
      swatch: "hl-identical",
      marks: p.highlights.map((h) => ({
        start: h.start,
        end: h.end,
        kind: h.kind,
        title: `${h.kind.replace("_", " ")} — ${titles.get(h.source_id ?? "") ?? "source"}`,
      })),
    });
  }
  const ls = r.local_similarity;
  if (ls?.status.state === "completed") {
    const marks = ls.references.flatMap((ref) =>
      ref.passages.map((ps) => ({
        start: ps.doc_start,
        end: ps.doc_end,
        kind: ps.kind,
        title: `${ps.kind === "exact" ? "Exact match" : `Near-duplicate (cosine ${ps.score.toFixed(2)})`} — ${ref.title}`,
      })),
    );
    if (marks.length) layers.push({ id: "local", label: "Reference matches", swatch: "hl-exact", marks });
  }
  const ai = r.ai_detection;
  if (ai?.status.state === "completed") {
    const marks = ai.sentences
      .filter((s) => s.highlighted_as_ai && s.start != null && s.end != null)
      .map((s) => ({
        start: s.start!,
        end: s.end!,
        kind: "ai",
        title: `Highlighted by provider as AI-like${s.generated_prob != null ? ` (p=${s.generated_prob.toFixed(2)})` : ""}`,
      }));
    if (marks.length) layers.push({ id: "ai", label: "AI-like sentences", swatch: "hl-ai", marks });
  }
  const d = r.duplication;
  if (d?.status.state === "completed" && d.pairs.length) {
    layers.push({
      id: "dup",
      label: "Repeated sentences",
      swatch: "hl-duplicate",
      marks: d.pairs.map((pr) => ({ start: pr.second_start, end: pr.second_end, kind: "duplicate", title: `Repeats an earlier sentence (cosine ${pr.cosine.toFixed(2)})` })),
    });
  }
  const g = r.grammar;
  if (g && g.issues.length) {
    layers.push({
      id: "grammar",
      label: "Writing issues",
      swatch: "hl-grammar",
      marks: g.issues.map((i) => ({ start: i.start, end: i.end, kind: "grammar", title: `${i.category}: ${i.message}` })),
    });
  }
  return layers;
}

/** Sentence/passage highlighter with toggleable layers. Text is rendered as text nodes (no HTML injection). */
export function HighlightedText({ report }: { report: AnalysisReport }) {
  const layers = useMemo(() => buildLayers(report), [report]);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const text = report.text ?? "";
  const segments = useMemo(
    () => segment(text, layers.filter((l) => !hidden.has(l.id)).flatMap((l) => l.marks)),
    [text, layers, hidden],
  );

  if (!text) return null;
  return (
    <div>
      {layers.length > 0 ? (
        <div className="no-print mb-3 flex flex-wrap gap-2" role="group" aria-label="Highlight layers">
          {layers.map((l) => {
            const on = !hidden.has(l.id);
            return (
              <button
                key={l.id}
                type="button"
                aria-pressed={on}
                onClick={() => {
                  const next = new Set(hidden);
                  if (on) next.add(l.id);
                  else next.delete(l.id);
                  setHidden(next);
                }}
                className={cx("flex min-h-11 items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium", on ? "border-brand" : "border-border opacity-60")}
              >
                <span className={cx("inline-block h-3 w-3 rounded-sm", l.swatch)} aria-hidden="true" />
                {l.label} ({l.marks.length})
              </button>
            );
          })}
        </div>
      ) : (
        <p className="mb-3 text-sm text-muted">No passages to highlight from the completed checks.</p>
      )}
      <div data-testid="highlighted-text" className="max-h-[32rem] min-w-0 overflow-x-auto overflow-y-auto whitespace-pre-wrap break-words rounded-lg border border-border bg-bg p-4 text-base leading-7 print:max-h-none">
        {segments.map((s) => {
          const kind = primaryKind(s.marks);
          if (!kind) return <span key={s.start}>{s.text}</span>;
          const title = s.marks.map((m) => m.title).filter(Boolean).join("\n");
          return (
            <mark key={s.start} className={cx("hl", `hl-${kind}`)} title={title}>
              {s.text}
            </mark>
          );
        })}
      </div>
    </div>
  );
}
