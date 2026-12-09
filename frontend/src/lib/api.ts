import type { AnalysisReport, AssistedText, AssistFeature, Checks, ExtractResponse, GroqStatus } from "./types";
import { analyzeLocally } from "./local-analysis";

export const REMOTE_API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/+$/, "");
export const hasRemoteApi = Boolean(REMOTE_API_BASE_URL);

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
    res = await fetch(`${REMOTE_API_BASE_URL}${path}`, { ...init, cache: "no-store" });
  } catch {
    throw new ApiError("Could not reach the configured analysis service. Check your connection and try again.", 0);
  }
  if (!res.ok) {
    let detail: unknown;
    try {
      detail = (await res.json()).detail;
    } catch {
      // The service may return an empty or non-JSON error response.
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

export async function startAnalysis(input: AnalyzeInput): Promise<AnalysisReport> {
  if (!hasRemoteApi) return analyzeLocally(input);
  return request<AnalysisReport>("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text: input.text,
      document_name: input.documentName,
      checks: input.checks,
      consent: { external_providers: input.consent },
      references: input.references.filter((reference) => reference.text.trim()),
      turnstile_token: input.turnstileToken ?? null,
    }),
  });
}

export function getReport(jobId: string): Promise<AnalysisReport> {
  if (!hasRemoteApi) throw new ApiError("Remote reports are unavailable in local browser mode.", 0);
  return request<AnalysisReport>(`/api/reports/${encodeURIComponent(jobId)}`);
}

export function deleteReport(jobId: string): Promise<void> {
  if (!hasRemoteApi) return Promise.resolve();
  return request<void>(`/api/reports/${encodeURIComponent(jobId)}`, { method: "DELETE" });
}

export function reportPdfUrl(jobId: string): string | null {
  return hasRemoteApi ? `${REMOTE_API_BASE_URL}/api/reports/${encodeURIComponent(jobId)}/pdf` : null;
}

function readAsArrayBuffer(file: File): Promise<ArrayBuffer> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => (reader.result instanceof ArrayBuffer ? resolve(reader.result) : reject(new Error("Could not read the file.")));
    reader.onerror = () => reject(new Error("The browser could not read this file."));
    reader.onabort = () => reject(new Error("File reading was cancelled."));
    reader.readAsArrayBuffer(file);
  });
}

function readAsText(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => (typeof reader.result === "string" ? resolve(reader.result) : reject(new Error("Could not read the file.")));
    reader.onerror = () => reject(new Error("The browser could not read this file."));
    reader.onabort = () => reject(new Error("File reading was cancelled."));
    reader.readAsText(file);
  });
}

function extractHtml(source: string): string {
  const document = new DOMParser().parseFromString(source, "text/html");
  document.querySelectorAll("script, style, noscript, template").forEach((element) => element.remove());
  return document.body.textContent?.replace(/\s+/gu, " ").trim() ?? "";
}

async function extractDocx(file: File): Promise<string> {
  const { unzipSync } = await import("fflate");
  let documentTooLarge = false;
  const archive = unzipSync(new Uint8Array(await readAsArrayBuffer(file)), {
    filter: (entry) => {
      if (entry.name !== "word/document.xml") return false;
      if (entry.originalSize > 20 * 1024 * 1024) {
        documentTooLarge = true;
        return false;
      }
      return true;
    },
  });
  if (documentTooLarge) throw new Error("The DOCX document body expands beyond the 20 MB safety limit.");
  const documentXml = archive["word/document.xml"];
  if (!documentXml) throw new Error("This DOCX file does not contain a readable document body.");
  const parsed = new DOMParser().parseFromString(new TextDecoder().decode(documentXml), "application/xml");
  if (parsed.querySelector("parsererror")) throw new Error("The DOCX document contains invalid XML.");
  const paragraphs = [...parsed.getElementsByTagNameNS("*", "p")];
  return paragraphs
    .map((paragraph) => {
      const pieces: string[] = [];
      for (const child of [...paragraph.getElementsByTagNameNS("*", "t")]) pieces.push(child.textContent ?? "");
      const breaks = [...paragraph.getElementsByTagNameNS("*", "tab")].length;
      return pieces.join("") + "\t".repeat(breaks);
    })
    .join("\n")
    .trim();
}

export async function extractDocument(file: File, onProgress: (pct: number) => void): Promise<ExtractResponse> {
  if (!file.size) throw new ApiError("The file is empty.", 400);
  if (file.size > 10 * 1024 * 1024) throw new ApiError("The file is larger than 10 MB.", 413);
  const extension = file.name.split(".").pop()?.toLocaleLowerCase();
  const supported = ["txt", "md", "csv", "json", "html", "htm", "docx"];
  if (!extension || !supported.includes(extension)) {
    throw new ApiError("Choose a TXT, Markdown, CSV, JSON, HTML or DOCX file.", 415);
  }
  onProgress(10);
  let text: string;
  if (extension === "docx") {
    text = await extractDocx(file);
  } else {
    const source = await readAsText(file);
    if (extension === "json") {
      try {
        text = JSON.stringify(JSON.parse(source), null, 2);
      } catch {
        throw new ApiError("This file is not valid JSON.", 400);
      }
    } else {
      text = extension === "html" || extension === "htm" ? extractHtml(source) : source;
    }
  }
  onProgress(100);
  if (!text.trim()) throw new ApiError("No readable text was found in this file.", 400);
  const words = text.match(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu)?.length ?? 0;
  return {
    filename: file.name,
    detected_type: extension === "docx" ? "docx" : "txt",
    pages: null,
    needs_ocr: false,
    ocr_available: false,
    warnings: ["File contents were extracted in your browser and were not uploaded."],
    text,
    stats: {
      words,
      characters: text.length,
      sentences: (text.match(/[^.!?\n]+[.!?]+/gu) ?? []).length,
      paragraphs: text.split(/\n\s*\n/u).filter((part) => part.trim()).length,
    },
  };
}

export function getGroqStatus(): Promise<GroqStatus> {
  if (!hasRemoteApi) throw new ApiError("AI-assisted explanations are disabled in local browser mode.", 0);
  return request<GroqStatus>("/api/providers/groq/status");
}

export function groqAssist(jobId: string, feature: AssistFeature, consent: boolean): Promise<AssistedText> {
  if (!hasRemoteApi) throw new ApiError("AI-assisted explanations are disabled in local browser mode.", 0);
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
