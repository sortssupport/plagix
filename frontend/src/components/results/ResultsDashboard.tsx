"use client";

import { useState } from "react";

import { deleteReport, reportPdfUrl } from "@/lib/api";
import { buildSummary } from "@/lib/summary";
import type { AnalysisReport, ProviderStatus } from "@/lib/types";

import { moduleLabel } from "../analyzer/AnalysisProgress";
import { Alert, Badge, Button, Card, Skeleton, StatusBadge } from "../ui";
import { HighlightedText } from "./HighlightedText";
import { AssistPanel } from "./AssistPanel";
import { AIProbabilityIndicator, SimilarityIndicator, Stat } from "./Indicators";
import { SourceTable } from "./SourceTable";

/** Shown in place of a score when a module did not complete. Never shows a value. */
function NotCompleted({ status }: { status: ProviderStatus }) {
  if (status.state === "pending") {
    return (
      <div className="space-y-2" aria-busy="true">
        <Skeleton className="h-24 w-24 rounded-full" />
        <Skeleton className="h-3 w-40" />
      </div>
    );
  }
  return (
    <div className="text-sm">
      <StatusBadge state={status.state} />
      {status.message && <p className="mt-2 text-muted">{status.message}</p>}
      <p className="mt-2 text-xs text-muted">No score is shown because this check did not complete.</p>
    </div>
  );
}

export function ResultsDashboard({ report: r, running, onReset }: { report: AnalysisReport; running: boolean; onReset: () => void }) {
  const [copied, setCopied] = useState(false);
  const [deleted, setDeleted] = useState(false);
  const text = r.text ?? "";
  const p = r.plagiarism;
  const ai = r.ai_detection;
  const ls = r.local_similarity;
  const dup = r.duplication;

  async function copy() {
    try {
      await navigator.clipboard.writeText(buildSummary(r));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      /* clipboard blocked */
    }
  }

  async function remove() {
    try {
      await deleteReport(r.job_id);
    } catch {
      /* already expired */
    }
    setDeleted(true);
    onReset();
  }

  return (
    <div className="space-y-6">
      {/* ---------------- Document info & actions */}
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand">Analysis report</p>
            <h2 className="mt-1 text-xl font-bold break-all">{r.document.name}</h2>
            <p className="mt-1 text-xs text-muted">Analyzed locally · {new Date(r.created_at).toLocaleString()}</p>
          </div>
          <div className="no-print flex flex-wrap gap-2">
            {reportPdfUrl(r.job_id) && (
              <a
                href={reportPdfUrl(r.job_id) ?? undefined}
                className="inline-flex min-h-11 items-center rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-strong dark:text-[#0b0e17]"
                aria-disabled={running}
                download
              >
                Download PDF
              </a>
            )}
            <Button variant="secondary" onClick={() => window.print()}>
              Print
            </Button>
            <Button variant="secondary" onClick={copy}>
              {copied ? "Copied" : "Copy summary"}
            </Button>
            <Button variant="secondary" onClick={onReset}>
              New analysis
            </Button>
            <Button variant="danger" onClick={remove} disabled={deleted}>
              Delete
            </Button>
          </div>
        </div>
        <dl className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat label="Words" value={r.document.words.toLocaleString()} />
          <Stat label="Characters" value={r.document.characters.toLocaleString()} />
          <Stat label="Sentences" value={r.document.sentences.toLocaleString()} />
          <Stat label="Paragraphs" value={r.document.paragraphs.toLocaleString()} />
        </dl>
        {running && <p className="mt-3 text-xs text-muted">Results update automatically as each check finishes. The PDF reflects results at download time.</p>}
      </Card>

      {r.warnings.length > 0 && (
        <div className="space-y-2">
          {r.warnings.map((w) => (
            <Alert key={w} tone="warn">
              {w}
            </Alert>
          ))}
        </div>
      )}

      {/* ---------------- Overview: separate metrics, never combined */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {p && (
          <Card>
            <h3 className="mb-4 font-semibold">External similarity</h3>
            {p.status.state === "completed" && p.external_similarity_percent != null ? (
              <>
                <SimilarityIndicator
                  value={p.external_similarity_percent}
                  label={p.method === "search_compare" ? "Matches sources found on the web & OpenAlex" : "Matches web & provider sources"}
                />
                <p className="mt-3 text-center text-sm">
                  {p.sources.length} matching source{p.sources.length === 1 ? "" : "s"}
                </p>
              </>
            ) : (
              <NotCompleted status={p.status} />
            )}
          </Card>
        )}
        {ai && (
          <Card data-testid="ai-card">
            <h3 className="mb-4 font-semibold">AI writing estimate</h3>
            {ai.status.state === "completed" ? (
              <>
                <p className="text-lg font-bold">{ai.category}</p>
                {ai.confidence_category && (
                  <p className="mt-1 text-sm text-muted">
                    Provider confidence: <Badge tone="brand">{ai.confidence_category}</Badge>
                  </p>
                )}
                {ai.class_probabilities && (
                  <div className="mt-4">
                    <AIProbabilityIndicator probabilities={ai.class_probabilities} />
                  </div>
                )}
                <p className="mt-3 text-xs text-muted">An estimate, not proof of authorship.</p>
              </>
            ) : (
              <NotCompleted status={ai.status} />
            )}
          </Card>
        )}
        {(dup || ls) && (
          <Card>
            <h3 className="mb-4 font-semibold">Local checks</h3>
            <div className="space-y-4">
              {ls && ls.status.state !== "not_requested" && (
                <div>
                  {ls.status.state === "completed" && ls.similarity_percent != null ? (
                    <SimilarityIndicator value={ls.similarity_percent} label="Similarity to your reference texts" size={92} />
                  ) : (
                    <NotCompleted status={ls.status} />
                  )}
                </div>
              )}
              {dup &&
                (dup.status.state === "completed" && dup.duplication_percent != null ? (
                  <div className="text-center">
                    <p className="text-2xl font-bold">{dup.duplication_percent.toFixed(1)}%</p>
                    <p className="text-xs text-muted">Internal duplication ({dup.pairs.length} repeated sentence{dup.pairs.length === 1 ? "" : "s"})</p>
                  </div>
                ) : (
                  <NotCompleted status={dup.status} />
                ))}
            </div>
          </Card>
        )}
      </div>

      {/* ---------------- Highlighted document */}
      <Card>
        <h3 className="mb-3 font-semibold">Highlighted document</h3>
        <HighlightedText report={r} />
      </Card>

      {/* ---------------- Plagiarism details */}
      {p?.status.state === "completed" && (
        <Card>
          <h3 className="mb-1 font-semibold">Matching sources</h3>
          <p className="mb-4 text-xs text-muted">{p.external_similarity_note}</p>
          {p.method === "search_compare" ? (
            <dl className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
              <Stat label="Identical-passage words" value={p.identical_words ?? "—"} />
              <Stat label="Near-duplicate words" value={p.minor_changed_words ?? "—"} />
              <Stat label="Sources compared" value={p.coverage?.candidates_compared ?? "—"} />
              <Stat label="Academic similarity" value={p.academic_similarity_percent != null ? `${p.academic_similarity_percent.toFixed(1)}%` : "Not available"} />
            </dl>
          ) : (
            <dl className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
              <Stat label="Identical words" value={p.identical_words ?? "—"} />
              <Stat label="Minor changes" value={p.minor_changed_words ?? "—"} />
              <Stat label="Related meaning" value={p.related_meaning_words ?? "—"} />
              <Stat label="Academic similarity" value={p.academic_similarity_percent != null ? `${p.academic_similarity_percent.toFixed(1)}%` : "Not available"} />
            </dl>
          )}
          {p.coverage && (
            <p className="mb-4 rounded-lg bg-surface-2 p-3 text-xs text-muted" data-testid="search-coverage">
              Searched {p.coverage.sentences_queried} of {p.coverage.sentences_total} sentences · {p.coverage.web_searches} web search
              {p.coverage.web_searches === 1 ? "" : "es"} · {p.coverage.academic_searches} academic search
              {p.coverage.academic_searches === 1 ? "" : "es"} · {p.coverage.candidates_compared} sources compared. {p.coverage.note}
            </p>
          )}
          {p.status.message && <p className="mb-4 text-xs text-muted">Note: {p.status.message}</p>}
          {p.academic_similarity_percent == null && <p className="mb-4 text-xs text-muted">{p.academic_note}</p>}
          <SourceTable sources={p.sources} text={text} highlights={p.highlights} />
        </Card>
      )}

      {/* ---------------- Local similarity details */}
      {ls?.status.state === "completed" && (
        <Card>
          <h3 className="mb-1 font-semibold">Reference text comparison</h3>
          <p className="mb-4 text-xs text-muted">{ls.note}</p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border text-xs uppercase tracking-wide text-muted">
                <tr>
                  <th scope="col" className="py-2 pr-3">Reference</th>
                  <th scope="col" className="py-2 pr-3 text-right">Matched words</th>
                  <th scope="col" className="py-2 pr-3 text-right">Document cosine</th>
                  <th scope="col" className="py-2 text-right">Fingerprint overlap</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {ls.references.map((ref) => (
                  <tr key={ref.reference_id}>
                    <td className="py-2 pr-3">{ref.title}</td>
                    <td className="py-2 pr-3 text-right tabular-nums">{ref.matched_words}</td>
                    <td className="py-2 pr-3 text-right tabular-nums">{ref.document_cosine.toFixed(2)}</td>
                    <td className="py-2 text-right tabular-nums">{(ref.fingerprint_containment * 100).toFixed(0)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* ---------------- AI details */}
      {ai && (
        <Card>
          <h3 className="mb-3 font-semibold">AI detection details</h3>
          {ai.status.state === "completed" && (
            <div className="mb-4 space-y-2 text-sm">
              {ai.provider_message && <p>“{ai.provider_message}” — {ai.status.provider}</p>}
              {ai.model_version && <p className="text-xs text-muted">Model version: {ai.model_version}</p>}
              {ai.sentences.length > 0 ? (
                <p className="text-xs text-muted">
                  {ai.sentences.filter((s) => s.highlighted_as_ai).length} of {ai.sentences.length} sentences highlighted by the provider.
                  {!ai.sentence_level_schema_verified && " Sentence-level fields are displayed as received and are pending validation against a live API response."}
                </p>
              ) : (
                <p className="text-xs text-muted">The provider returned no sentence-level detail.</p>
              )}
            </div>
          )}
          <h4 className="mb-2 text-sm font-semibold">Limitations</h4>
          <ul className="list-disc space-y-1 pl-5 text-sm text-muted">
            {ai.limitations.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </Card>
      )}

      {/* ---------------- Grammar */}
      {r.grammar && (
        <Card>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-semibold">Grammar &amp; writing</h3>
            <StatusBadge state={r.grammar.status.state} />
          </div>
          {r.grammar.status.message && <p className="mb-3 text-sm text-muted">{r.grammar.status.message}</p>}
          {r.grammar.readability && (
            <dl className="mb-4 grid grid-cols-3 gap-3">
              <Stat label="Flesch reading ease" value={r.grammar.readability.flesch_reading_ease} />
              <Stat label="Grade level (approx.)" value={r.grammar.readability.flesch_kincaid_grade} />
              <Stat label="Words / sentence" value={r.grammar.readability.avg_words_per_sentence} />
            </dl>
          )}
          {r.grammar.issues.length ? (
            <ul className="divide-y divide-border text-sm">
              {r.grammar.issues.slice(0, 100).map((i) => (
                <li key={`${i.start}-${i.rule_id}`} className="py-2">
                  <Badge tone={i.source === "local" ? "neutral" : "warn"}>{i.category}</Badge>{" "}
                  <span className="font-medium">“{text.slice(i.start, i.end).slice(0, 80)}”</span> — {i.message}
                  {i.replacements.length > 0 && <span className="text-muted"> Suggestion: {i.replacements.slice(0, 3).join(", ")}</span>}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted">No issues flagged by the checks that ran.</p>
          )}
          <p className="mt-3 text-xs text-muted">{r.grammar.local_checks_note}</p>
        </Card>
      )}

      {/* ---------------- Citations */}
      {r.citations && r.citations.status.state === "completed" && (
        <Card>
          <h3 className="mb-3 font-semibold">Citations</h3>
          {r.citations.status.message && <p className="mb-3 text-sm text-muted">{r.citations.status.message}</p>}
          <dl className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label="Detected style" value={r.citations.detected_style ?? "Not determined"} />
            <Stat label="In-text citations" value={r.citations.in_text_citations} />
            <Stat label="Reference entries" value={r.citations.entries.length} />
            <Stat label="DOIs found" value={r.citations.dois_found.length} />
          </dl>
          {r.citations.warnings.map((w) => (
            <div key={w} className="mb-2">
              <Alert tone="warn">{w}</Alert>
            </div>
          ))}
          {r.citations.entries.length > 0 && (
            <ul className="mt-3 divide-y divide-border text-sm">
              {r.citations.entries.map((e, idx) => (
                <li key={idx} className="py-2">
                  <p>{e.text}</p>
                  <p className="mt-1 flex flex-wrap gap-2 text-xs">
                    {e.doi && (
                      <Badge tone={e.verification === "verified" ? "ok" : e.verification === "not_checked" ? "neutral" : "warn"}>
                        DOI {e.verification.replace("_", " ")}
                      </Badge>
                    )}
                    {e.cited_in_text === false && <Badge tone="warn">Not cited in text</Badge>}
                    {e.metadata?.title && <span className="text-muted">Crossref: {e.metadata.title}{e.metadata.year ? ` (${e.metadata.year})` : ""}</span>}
                  </p>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-3 text-xs text-muted">{r.citations.note}</p>
        </Card>
      )}

      {/* ---------------- AI-assisted explanations (Groq) */}
      <AssistPanel report={r} />

      {/* ---------------- Provider status */}
      <Card>
        <h3 className="mb-3 font-semibold">Provider status</h3>
        <ul className="divide-y divide-border text-sm">
          {r.statuses.map((s) => (
            <li key={s.module} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <span>
                {moduleLabel(s.module)} <span className="text-xs text-muted">· {s.provider}</span>
              </span>
              <StatusBadge state={s.state} />
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
