"use client";

import { useState } from "react";

import type { Source } from "@/lib/types";

import { Badge } from "../ui";

const CATEGORY_LABEL: Record<Source["category"], string> = {
  web: "Web",
  academic: "Academic",
  copyleaks_database: "Provider database",
  batch: "Batch",
  repository: "Repository",
};

const RETRIEVAL_LABEL: Record<Source["retrieval"], string> = {
  passages_retrieved: "Passages highlighted",
  passages_pending: "Retrieving passages…",
  summary_only: "Summary only",
};

const MATCH_LABEL: Record<string, string> = {
  identical: "Identical passage",
  minor_changes: "Near-duplicate sentence",
};

type Span = { start: number; end: number; source_id: string | null; kind: string };

/** Matched sources, sorted by matched words. Matched words are per source and are not additive. */
export function SourceTable({ sources, text, highlights }: { sources: Source[]; text: string; highlights: Span[] }) {
  const [open, setOpen] = useState<string | null>(null);
  if (!sources.length) return <p className="text-sm text-muted">No matching sources were found.</p>;
  return (
    <div className="max-w-full overflow-x-auto">
      <table className="w-full text-left text-sm" data-testid="source-table">
        <caption className="sr-only">Matching sources</caption>
        <thead className="border-b border-border text-xs uppercase tracking-wide text-muted">
          <tr>
            <th scope="col" className="py-2 pr-3">Source</th>
            <th scope="col" className="py-2 pr-3">Type</th>
            <th scope="col" className="py-2 pr-3 text-right">Matched words</th>
            <th scope="col" className="py-2">Passages</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {sources.map((s) => {
            const matches = s.matches ?? [];
            const spans = highlights.filter((h) => h.source_id === s.id);
            const count = matches.length || spans.length;
            const isOpen = open === s.id;
            return (
              <tr key={s.id} className="align-top">
                <td className="py-3 pr-3">
                  <p className="font-medium">{s.title}</p>
                  {s.url && (
                    <a href={s.url} target="_blank" rel="noopener noreferrer nofollow" className="break-all text-xs text-brand underline">
                      {s.url}
                    </a>
                  )}
                  {(s.doi || s.year || (s.authors && s.authors.length > 0)) && (
                    <p className="mt-0.5 text-xs text-muted">
                      {[s.authors?.slice(0, 3).join(", ") + (s.authors && s.authors.length > 3 ? " et al." : ""), s.year, s.doi && `DOI ${s.doi}`]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                  )}
                  {s.introduction && !isOpen && <p className="mt-1 line-clamp-2 text-xs text-muted">{s.introduction}</p>}
                  {isOpen && matches.length > 0 && (
                    <ul className="mt-2 space-y-2">
                      {matches.map((m) => (
                        <li key={`${m.doc_start}-${m.kind}`} className="rounded border border-border p-2 text-xs">
                          <p className="mb-1 font-semibold">
                            {MATCH_LABEL[m.kind] ?? m.kind} · {m.words} words
                            {m.kind !== "identical" && ` · cosine ${m.score.toFixed(2)}`}
                          </p>
                          <div className="grid gap-2 sm:grid-cols-2">
                            <div>
                              <p className="text-[10px] uppercase tracking-wide text-muted">Your text</p>
                              <p className={m.kind === "identical" ? "hl hl-identical" : "hl hl-minor_changes"}>{text.slice(m.doc_start, m.doc_end)}</p>
                            </div>
                            <div>
                              <p className="text-[10px] uppercase tracking-wide text-muted">Source text</p>
                              <p className="rounded bg-surface-2 p-1">{m.source_excerpt}</p>
                            </div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                  {isOpen && matches.length === 0 && spans.length > 0 && (
                    <ul className="mt-2 space-y-1.5">
                      {spans.map((h) => (
                        <li key={`${h.start}-${h.kind}`} className="rounded bg-surface-2 p-2 text-xs">
                          <span className="font-semibold">{h.kind.replace("_", " ")}:</span> {text.slice(h.start, h.end)}
                        </li>
                      ))}
                    </ul>
                  )}
                </td>
                <td className="py-3 pr-3">
                  <Badge>{CATEGORY_LABEL[s.category] ?? s.category}</Badge>
                  {s.provider && <p className="mt-1 text-[10px] uppercase tracking-wide text-muted">via {s.provider}</p>}
                </td>
                <td className="py-3 pr-3 text-right font-semibold tabular-nums">
                  {s.matched_words}
                  {s.similarity_percent != null && <p className="text-xs font-normal text-muted">{s.similarity_percent.toFixed(1)}%</p>}
                </td>
                <td className="py-3 text-xs text-muted">
                  {count > 0 ? (
                    <button type="button" className="text-brand underline" onClick={() => setOpen(isOpen ? null : s.id)} aria-expanded={isOpen}>
                      {isOpen ? "Hide" : `Show ${count}`}
                    </button>
                  ) : (
                    RETRIEVAL_LABEL[s.retrieval]
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
