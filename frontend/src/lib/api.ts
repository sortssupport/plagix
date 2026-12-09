// Browser-side API client. Calls the same-origin proxy at /api/*, which adds server-side
// credentials; no secrets exist in the client bundle.

import type { AnalysisReport, AssistedText, AssistFeature, Checks, ExtractResponse, GroqStatus } from "./types";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

function messageFrom(detail: unknown, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && "message" in detail && typeof detail.message === "string") {
    return detail.message;
  }
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  return fallback;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, { ...init, cache: "no-store" });
  } catch {
    throw new ApiError("Could not reach the analysis service. Check your connection and try again.", 0);
  }
  if (!res.ok) {
    let detail: unknown;
    try {
      detail = (await res.json()).detail;
    } catch {
      /* ignore */
    }
    const fallback =
      res.status === 429 ? "Too many requests. Please wait a minute and try again." : `Request failed (${res.status}).`;
    throw new ApiError(messageFrom(detail, fallback), res.status);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export interface AnalyzeInput {
  text: string;
  documentName: string;
  checks: Checks;
  consent: boolean;
  references: { title: string; text: string }[];
  turnstileToken?: string | null;
}

export function startAnalysis(input: AnalyzeInput): Promise<AnalysisReport> {
  return request<AnalysisReport>("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text: input.text,
      document_name: input.documentName,
      checks: input.checks,
      consent: { external_providers: input.consent },
      references: input.references.filter((r) => r.text.trim()),
      turnstile_token: input.turnstileToken ?? null,
    }),
  });
}

export function getReport(jobId: string): Promise<AnalysisReport> {
  return request<AnalysisReport>(`/api/reports/${encodeURIComponent(jobId)}`);
}

export function deleteReport(jobId: string): Promise<void> {
  return request<void>(`/api/reports/${encodeURIComponent(jobId)}`, { method: "DELETE" });
}

export function reportPdfUrl(jobId: string): string {
  return `/api/reports/${encodeURIComponent(jobId)}/pdf`;
}

/** Upload with progress (fetch has no upload progress events). */
export function extractDocument(file: File, onProgress: (pct: number) => void): Promise<ExtractResponse> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/documents/extract");
    xhr.responseType = "json";
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) resolve(xhr.response as ExtractResponse);
      else reject(new ApiError(messageFrom(xhr.response?.detail, `Upload failed (${xhr.status}).`), xhr.status));
    };
    xhr.onerror = () => reject(new ApiError("Upload failed. Check your connection and try again.", 0));
    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}

// ---------------------------------------------------------------- Groq (AI-assisted explanations)

export function getGroqStatus(): Promise<GroqStatus> {
  return request<GroqStatus>("/api/providers/groq/status");
}

export function groqAssist(jobId: string, feature: AssistFeature, consent: boolean): Promise<AssistedText> {
  const summary = feature === "report_summary";
  return request<AssistedText>(summary ? "/api/groq/summarize" : "/api/groq/explain", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      job_id: jobId,
      ...(summary ? {} : { feature }),
      consent: { send_excerpts_to_groq: consent },
    }),
  });
}
