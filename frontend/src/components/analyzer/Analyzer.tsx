"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, getReport, hasRemoteApi, startAnalysis } from "@/lib/api";
import { countWords } from "@/lib/highlight";
import type { AnalysisReport, Checks, ExtractResponse } from "@/lib/types";

import { ResultsDashboard } from "../results/ResultsDashboard";
import { Alert, Button, Card, Spinner, cx } from "../ui";
import { AnalysisProgress } from "./AnalysisProgress";
import { FileUploader } from "./FileUploader";
import { PrivacyNotice } from "./PrivacyNotice";
import { Turnstile } from "./Turnstile";

const MAX_CHARS = 150_000;
const MIN_WORDS = 20;
const CHECK_LABELS: { key: keyof Checks; label: string; hint: string }[] = [
  { key: "plagiarism", label: "Text similarity", hint: "Supplied references" },
  { key: "ai_detection", label: "AI patterns", hint: "No authorship verdict" },
  { key: "duplicate", label: "Duplicates", hint: "Within this text" },
  { key: "citations", label: "Citations", hint: "Pattern checks" },
  { key: "grammar", label: "Writing quality", hint: "Local heuristics" },
];

type Phase = "edit" | "submitting" | "running" | "done";

export function Analyzer({ defaultChecks, headingId }: { defaultChecks: Checks; headingId?: string }) {
  const [text, setText] = useState("");
  const [docName, setDocName] = useState("Pasted text");
  const [docNotes, setDocNotes] = useState<string[]>([]);
  const [checks, setChecks] = useState<Checks>(defaultChecks);
  const [consent, setConsent] = useState(false);
  const [refs, setRefs] = useState<{ title: string; text: string }[]>([]);
  const [phase, setPhase] = useState<Phase>("edit");
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [turnstileReset, setTurnstileReset] = useState(0);
  const poll = useRef<{ timer?: ReturnType<typeof setTimeout>; cancelled: boolean }>({ cancelled: false });

  const words = countWords(text);
  const tooLong = text.length > MAX_CHARS;
  const tooShort = words < MIN_WORDS;
  const anyCheck = Object.values(checks).some(Boolean);
  const reset = useCallback(() => {
    poll.current.cancelled = true;
    clearTimeout(poll.current.timer);
    setText("");
    setDocName("Pasted text");
    setDocNotes([]);
    setChecks(defaultChecks);
    setConsent(false);
    setRefs([]);
    setReport(null);
    setError(null);
    setToken(null);
    setTurnstileReset((value) => value + 1);
    setPhase("edit");
  }, [defaultChecks]);

  const onExtracted = useCallback((result: ExtractResponse) => {
    setText(result.text);
    setDocName(result.filename);
    setDocNotes([...result.warnings]);
  }, []);

  useEffect(() => {
    return () => {
      poll.current.cancelled = true;
      clearTimeout(poll.current.timer);
    };
  }, []);

  const pollReport = useCallback((jobId: string, startedAt: number) => {
    const current = poll.current;
    const tick = async () => {
      if (current.cancelled) return;
      try {
        const result = await getReport(jobId);
        if (current.cancelled) return;
        setReport(result);
        if (result.completed) {
          setPhase("done");
          return;
        }
      } catch (reason) {
        if (reason instanceof ApiError && reason.status === 404) {
          setError("This analysis has expired or was deleted.");
          setPhase("done");
          return;
        }
      }
      if (Date.now() - startedAt > 20 * 60 * 1000) {
        setError("Stopped waiting for results. Some providers did not respond in time.");
        setPhase("done");
        return;
      }
      current.timer = setTimeout(tick, 3000);
    };
    current.timer = setTimeout(tick, 800);
  }, []);

  async function submit() {
    setError(null);
    setPhase("submitting");
    poll.current = { cancelled: false };
    try {
      const r = await startAnalysis({ text, documentName: docName, checks, consent, references: refs, turnstileToken: token });
      setReport(r);
      if (r.completed) setPhase("done");
      else {
        setPhase("running");
        pollReport(r.job_id, Date.now());
      }
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
      setPhase("edit");
    } finally {
      setToken(null);
      setTurnstileReset((n) => n + 1);
    }
  }

  if (report && phase !== "edit") {
    return (
      <div className="space-y-6">
        {phase === "running" && (
          <Card>
            <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold">
              <Spinner /> Analyzing “{report.document.name}”
            </h2>
            <AnalysisProgress statuses={report.statuses} passagesPending={report.plagiarism?.sources.some((source) => source.retrieval === "passages_pending")} />
          </Card>
        )}
        {error && <Alert tone="danger">{error}</Alert>}
        <ResultsDashboard report={report} running={phase === "running"} onReset={reset} />
      </div>
    );
  }

  const disabled = phase === "submitting";
  return (
    <Card className="p-4 sm:p-6">
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <label htmlFor="plagix-text" id={headingId} className="text-base font-semibold">
          Paste your text
        </label>
        <WordCounter words={words} chars={text.length} />
      </div>
      <textarea
        id="plagix-text"
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          if (docName !== "Pasted text" && !e.target.value) setDocName("Pasted text");
        }}
        disabled={disabled}
        rows={12}
        placeholder="Paste or type at least 20 words…"
        className={cx(
          "w-full min-w-0 resize-y rounded-lg border bg-bg p-4 text-base leading-relaxed outline-none focus:border-brand focus:ring-2 focus:ring-brand/20",
          tooLong ? "border-danger" : "border-border",
        )}
        aria-describedby="plagix-text-help"
        spellCheck
      />
      <p id="plagix-text-help" className="mt-1.5 text-xs text-muted">
        {tooLong
          ? `Text exceeds ${MAX_CHARS.toLocaleString()} characters. Please shorten it.`
          : docName !== "Pasted text"
            ? `Text extracted from ${docName}. You can edit it before analysing.`
            : "Up to 150,000 characters."}
      </p>
      {docNotes.length > 0 && (
        <div className="mt-3 space-y-2">
          {docNotes.map((n) => (
            <Alert key={n} tone="info">
              {n}
            </Alert>
          ))}
        </div>
      )}

      <div className="mt-4">
        <FileUploader key={turnstileReset} onExtracted={onExtracted} disabled={disabled} />
      </div>

      <fieldset className="mt-6">
        <legend className="mb-2 text-sm font-semibold">Checks to run</legend>
        <div className="flex flex-wrap gap-2">
          {CHECK_LABELS.map((c) => (
            <label
              key={c.key}
              className={cx(
                "flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-sm",
                checks[c.key] ? "border-brand bg-brand-soft" : "border-border",
              )}
            >
              <input
                type="checkbox"
                checked={checks[c.key]}
                onChange={(e) => setChecks({ ...checks, [c.key]: e.target.checked })}
                className="accent-[var(--brand)]"
              />
              <span className="font-medium">{c.label}</span>
              <span className="text-xs text-muted">{c.hint}</span>
            </label>
          ))}
        </div>
      </fieldset>

      {(checks.duplicate || checks.plagiarism) && (
        <details className="mt-4 rounded-lg border border-border p-3" open={refs.length > 0}>
          <summary className="cursor-pointer text-sm font-semibold">
            Compare with your own reference texts <span className="font-normal text-muted">(optional, up to 5, runs locally)</span>
          </summary>
          <div className="mt-3 space-y-3">
            {refs.map((r, i) => (
              <div key={i} className="space-y-2 rounded-lg bg-surface-2 p-3">
                <div className="flex items-center gap-2">
                  <input
                    value={r.title}
                    maxLength={200}
                    onChange={(e) => setRefs(refs.map((x, j) => (j === i ? { ...x, title: e.target.value } : x)))}
                    className="min-w-0 flex-1 rounded-md border border-border bg-bg px-2 py-1.5 text-base"
                    aria-label={`Reference ${i + 1} title`}
                  />
                  <Button variant="ghost" type="button" onClick={() => setRefs(refs.filter((_, j) => j !== i))} aria-label={`Remove reference ${i + 1}`}>
                    Remove
                  </Button>
                </div>
                <textarea
                  value={r.text}
                  rows={4}
                  onChange={(e) => setRefs(refs.map((x, j) => (j === i ? { ...x, text: e.target.value } : x)))}
                  className="w-full min-w-0 rounded-md border border-border bg-bg p-2 text-base"
                  placeholder="Paste the reference text…"
                  aria-label={`Reference ${i + 1} text`}
                />
              </div>
            ))}
            {refs.length < 5 && (
              <Button type="button" variant="secondary" onClick={() => setRefs([...refs, { title: `Reference ${refs.length + 1}`, text: "" }])}>
                + Add reference text
              </Button>
            )}
          </div>
        </details>
      )}

      {hasRemoteApi && <div className="mt-5">
        <PrivacyNotice checks={checks} consent={consent} onConsent={setConsent} />
      </div>}

      {hasRemoteApi && <div className="mt-4">
        <Turnstile onToken={setToken} resetKey={turnstileReset} />
      </div>}

      {error && (
        <div className="mt-4">
          <Alert tone="danger" title="Analysis could not start">
            {error}
          </Alert>
        </div>
      )}

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <Button
          type="button"
          onClick={submit}
          disabled={disabled || tooShort || tooLong || !anyCheck || (hasRemoteApi && Boolean(process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY) && !token)}
          className="min-w-40 px-6 py-3 text-base"
        >
          {phase === "submitting" ? (
            <>
              <Spinner /> Starting…
            </>
          ) : (
            "Analyze"
          )}
        </Button>
        {tooShort && text.length > 0 && <span className="text-sm text-muted">Add at least {MIN_WORDS - words} more word(s).</span>}
        {!anyCheck && <span className="text-sm text-danger">Select at least one check.</span>}
      </div>
    </Card>
  );
}

export function WordCounter({ words, chars }: { words: number; chars: number }) {
  return (
    <p className="text-xs text-muted" aria-live="polite">
      <span className="font-semibold text-text">{words.toLocaleString()}</span> words ·{" "}
      <span className="font-semibold text-text">{chars.toLocaleString()}</span> characters
    </p>
  );
}
