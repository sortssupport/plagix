"use client";

import { useEffect, useState } from "react";

import { ApiError, getGroqStatus, groqAssist, hasRemoteApi } from "@/lib/api";
import type { AnalysisReport, AssistedText, AssistFeature, GroqStatus } from "@/lib/types";

import { Alert, Badge, Button, Card, Spinner } from "../ui";

const FEATURES: { id: AssistFeature; label: string; hint: string }[] = [
  { id: "findings", label: "Explain findings", hint: "Sends result values only" },
  { id: "matches", label: "Summarize confirmed matches", hint: "Sends matched excerpts" },
  { id: "academic", label: "Explain reference metadata", hint: "Sends reference entries" },
  { id: "writing", label: "Writing-pattern observations", hint: "Sends measured indicators" },
  { id: "improvements", label: "Suggest improvements", hint: "Sends flagged excerpts" },
  { id: "report_summary", label: "Summary for PDF report", hint: "Added to the PDF" },
];

/** AI-assisted explanations via Groq. Clearly labelled; never an AI-detection result or a score. */
export function AssistPanel({ report }: { report: AnalysisReport }) {
  const [status, setStatus] = useState<GroqStatus | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState<AssistFeature | null>(null);
  const [results, setResults] = useState<Partial<Record<AssistFeature, AssistedText>>>(report.assisted ?? {});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!hasRemoteApi) return;
    let cancelled = false;
    getGroqStatus()
      .then((s) => !cancelled && setStatus(s))
      .catch((e) => !cancelled && setStatusError(e instanceof ApiError ? e.message : "Status unavailable."));
    return () => {
      cancelled = true;
    };
  }, []);

  if (!hasRemoteApi) return null;

  async function run(feature: AssistFeature) {
    setError(null);
    setBusy(feature);
    try {
      const r = await groqAssist(report.job_id, feature, consent);
      setResults((prev) => ({ ...prev, [feature]: r }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "The request failed.");
    } finally {
      setBusy(null);
    }
  }

  const enabled = status?.enabled && status.configured;
  return (
    <Card data-testid="assist-panel">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">AI-assisted explanations</h3>
        {status ? (
          enabled ? (
            <Badge tone="brand">Groq · {status.model}</Badge>
          ) : (
            <Badge tone="warn">{status.enabled ? "Groq unavailable" : "Groq disabled"}</Badge>
          )
        ) : statusError ? (
          <Badge tone="danger">Status unavailable</Badge>
        ) : (
          <Badge>
            <Spinner className="mr-1 h-3 w-3" /> Checking
          </Badge>
        )}
      </div>
      <p className="mb-4 text-sm text-muted">
        A language model hosted by Groq can rephrase the completed results above in plain language. It only sees results this
        analysis produced, and links, DOIs and percentages that aren&apos;t in your results are removed. It is <strong>not</strong>{" "}
        an AI-authorship detector and gives no AI probability.
      </p>

      {status && !enabled && <Alert tone="info">{status.detail}</Alert>}
      {statusError && <Alert tone="danger">{statusError}</Alert>}

      {enabled && (
        <>
          <label className="mb-4 flex cursor-pointer items-start gap-3 rounded-lg border border-border bg-surface-2 p-3 text-sm">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--brand)]"
            />
            <span>
              <span className="font-semibold">Send result details and short flagged excerpts to Groq.</span>{" "}
              <span className="text-muted">
                Never the whole document. Groq processes data under its own terms (US-hosted). By default it does not retain
                inference data, but it may log requests for up to 30 days when investigating abuse.
              </span>
            </span>
          </label>
          <div className="flex flex-wrap gap-2">
            {FEATURES.map((f) => (
              <Button key={f.id} variant="secondary" disabled={busy !== null || report.completed === false} onClick={() => run(f.id)} title={f.hint}>
                {busy === f.id && <Spinner />}
                {f.label}
              </Button>
            ))}
          </div>
          {!report.completed && <p className="mt-2 text-xs text-muted">Available when the analysis has finished.</p>}
        </>
      )}

      {error && (
        <div className="mt-4">
          <Alert tone="danger">{error}</Alert>
        </div>
      )}

      <div className="mt-4 space-y-3">
        {FEATURES.filter((f) => results[f.id]).map((f) => {
          const r = results[f.id]!;
          return (
            <section key={f.id} className="rounded-lg border border-border p-4" aria-label={f.label}>
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h4 className="text-sm font-semibold">{f.label}</h4>
                <Badge tone={r.state === "completed" ? "ok" : r.state === "failed" ? "danger" : "warn"}>{r.state.replace("_", " ")}</Badge>
              </div>
              {r.state === "completed" && r.text ? (
                <>
                  <p className="mb-2 text-xs font-medium text-brand">{r.label}</p>
                  <div className="whitespace-pre-wrap text-sm leading-relaxed">{r.text}</div>
                  <p className="mt-2 text-xs text-muted">
                    Model {r.model}
                    {r.excerpt_words_sent > 0 && ` · ${r.excerpt_words_sent} excerpt words sent`}
                  </p>
                  {r.warnings.map((w) => (
                    <p key={w} className="mt-1 text-xs text-warn">
                      {w}
                    </p>
                  ))}
                </>
              ) : (
                <p className="text-sm text-muted">{r.message}</p>
              )}
            </section>
          );
        })}
      </div>
    </Card>
  );
}
