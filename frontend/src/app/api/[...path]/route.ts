// Same-origin proxy to the FastAPI backend.
// - Adds INTERNAL_API_KEY server-side, so no credential ever reaches the browser.
// - Only allowlisted public endpoints are reachable; webhooks, admin and deep health
//   checks are not exposed through the frontend.

import type { NextRequest } from "next/server";

const BACKEND = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const MAX_BODY = 12 * 1024 * 1024;

const ALLOW: { method: string; pattern: RegExp }[] = [
  { method: "POST", pattern: /^analyze$/ },
  { method: "GET", pattern: /^reports\/[0-9a-f]{32}(\/pdf)?$/ },
  { method: "DELETE", pattern: /^reports\/[0-9a-f]{32}$/ },
  { method: "POST", pattern: /^documents\/(extract|upload)$/ },
  { method: "POST", pattern: /^(duplicate|grammar|citations)\/check$/ },
  { method: "POST", pattern: /^plagiarism\/(check|submit)$/ },
  { method: "GET", pattern: /^plagiarism\/(status|report)\/[0-9a-f]{32}$/ },
  { method: "POST", pattern: /^ai-detection\/check$/ },
  { method: "GET", pattern: /^ai-detection\/status\/[0-9a-f]{32}$/ },
  { method: "GET", pattern: /^health$/ },
  { method: "GET", pattern: /^providers\/groq\/status$/ },
  { method: "POST", pattern: /^groq\/(explain|summarize)$/ },
];

const PASS_RESPONSE_HEADERS = ["content-type", "content-disposition", "retry-after", "cache-control"];

async function proxy(request: NextRequest, ctx: RouteContext<"/api/[...path]">) {
  const { path } = await ctx.params;
  const joined = path.join("/");
  if (!ALLOW.some((a) => a.method === request.method && a.pattern.test(joined))) {
    return Response.json({ detail: "Not found." }, { status: 404 });
  }

  const declared = Number(request.headers.get("content-length") || 0);
  if (declared > MAX_BODY) return Response.json({ detail: "Request body too large." }, { status: 413 });

  const headers = new Headers();
  const ct = request.headers.get("content-type");
  if (ct) headers.set("content-type", ct);
  const key = process.env.INTERNAL_API_KEY;
  if (key) headers.set("x-api-key", key);
  // Client IP for backend rate limiting (backend must trust this proxy: uvicorn --forwarded-allow-ips).
  const fwd = request.headers.get("x-forwarded-for") || request.headers.get("x-real-ip");
  if (fwd) headers.set("x-forwarded-for", fwd);

  let body: ArrayBuffer | undefined;
  if (request.method !== "GET" && request.method !== "DELETE") {
    body = await request.arrayBuffer();
    if (body.byteLength > MAX_BODY) return Response.json({ detail: "Request body too large." }, { status: 413 });
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND}/api/${joined}`, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(120_000),
    });
  } catch {
    return Response.json({ detail: "The analysis service is unavailable. Please try again shortly." }, { status: 502 });
  }

  const out = new Headers({ "cache-control": "no-store" });
  for (const h of PASS_RESPONSE_HEADERS) {
    const v = upstream.headers.get(h);
    if (v) out.set(h, v);
  }
  return new Response(upstream.body, { status: upstream.status, headers: out });
}

export { proxy as GET, proxy as POST, proxy as DELETE };
