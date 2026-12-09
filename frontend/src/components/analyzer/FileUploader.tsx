"use client";

import { useRef, useState } from "react";

import { ApiError, extractDocument } from "@/lib/api";
import type { ExtractResponse } from "@/lib/types";

import { Alert, cx } from "../ui";

const MAX_BYTES = 10 * 1024 * 1024;
const ACCEPT = ".txt,.md,.csv,.json,.html,.htm,.docx,text/plain,text/markdown,text/csv,application/json,text/html,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

export function FileUploader({ onExtracted, disabled }: { onExtracted: (r: ExtractResponse) => void; disabled?: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handle(file: File | undefined) {
    if (!file) return;
    setError(null);
    // Validate locally before reading the file into browser memory.
    if (file.size === 0) return setError("The file is empty.");
    if (file.size > MAX_BYTES) return setError("The file is larger than 10 MB.");
    if (!/\.(txt|md|csv|json|html|htm|docx)$/i.test(file.name)) {
      return setError("Please upload a TXT, Markdown, CSV, JSON, HTML or DOCX file.");
    }
    setProgress(0);
    try {
      const r = await extractDocument(file, setProgress);
      onExtracted(r);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : e instanceof Error ? e.message : "Could not read the file.");
    } finally {
      setProgress(null);
      if (input.current) input.current.value = "";
    }
  }

  const busy = progress !== null;
  return (
    <div>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (!disabled && !busy) handle(e.dataTransfer.files[0]);
        }}
        className={cx(
          "flex flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed p-5 text-center text-sm transition-colors",
          drag ? "border-brand bg-brand-soft" : "border-border",
        )}
      >
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="text-muted" aria-hidden="true">
          <path d="M12 16V4m0 0-4 4m4-4 4 4M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" />
        </svg>
        <p>
          <button
            type="button"
            disabled={disabled || busy}
            onClick={() => input.current?.click()}
            className="min-h-11 px-2 font-semibold text-brand underline-offset-2 hover:underline disabled:opacity-50"
          >
            Upload a document
          </button>{" "}
          <span className="text-muted">or drag and drop</span>
        </p>
        <p className="text-xs text-muted">TXT, MD, CSV, JSON, HTML or DOCX · up to 10 MB · read in this browser</p>
        <input
          ref={input}
          type="file"
          accept={ACCEPT}
          className="sr-only"
          aria-label="Upload document"
          onChange={(e) => handle(e.target.files?.[0])}
        />
        {busy && (
          <div className="mt-2 w-full max-w-xs" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100} aria-label="Upload progress">
            <div className="h-1.5 overflow-hidden rounded-full bg-surface-2">
              <div className="h-full bg-brand transition-all" style={{ width: `${progress}%` }} />
            </div>
            <p className="mt-1 text-xs text-muted">{progress! < 100 ? `Uploading… ${progress}%` : "Extracting text…"}</p>
          </div>
        )}
      </div>
      {error && (
        <div className="mt-3">
          <Alert tone="danger" title="Could not read the file">
            {error}
          </Alert>
        </div>
      )}
    </div>
  );
}
