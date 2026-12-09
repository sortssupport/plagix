# PROJECT AUDIT — PLAGIX Plagiarism & AI Detector

Audit date: 2026-12-09
Location: `c:\plagix`

## 1. Repository state at audit time

| Item | Finding |
|---|---|
| Files | **None.** The directory was empty (no source, no config, no hidden files). |
| Version control | Not a git repository. |
| package.json | Absent. |
| Next.js config | Absent. |
| Routing structure | Absent. |
| Components | Absent. |
| Environment configuration | Absent (no `.env*`). |
| Existing API integrations | None. |
| Deployment configuration | None (no Dockerfile, vercel.json, CI workflows). |
| SEO implementation | None. |
| Existing SORTS conventions | None found in this directory. If other SORTS repositories exist, their conventions (naming, lint config, design tokens) should be supplied so this project can align with them. |

**Conclusion:** greenfield build. There is no working functionality to preserve, and nothing was deleted.

## 2. Local toolchain

| Tool | Version |
|---|---|
| Node.js | 24.18.0 |
| npm | 11.16.0 |
| Python | 3.12.10 |
| pip | 26.2.1 |
| git | 2.56.1 |
| OS | Windows 11 |

## 3. Provider documentation review (performed 2026-12-09)

The official documentation was read before any adapter code was written. Details are in [API_INTEGRATION.md](API_INTEGRATION.md). Findings that affect the design:

1. **Copyleaks has no confirmed scan-status GET endpoint.** Completion is delivered only through webhooks (`completed`, `error`, `creditschecked`, `indexed`). The "status polling fallback" requested in the brief therefore cannot poll Copyleaks. It is implemented as polling of *our own* job store, plus a scan timeout. This needs a publicly reachable HTTPS URL for the backend.
2. **Copyleaks matched passages** come from the asynchronous *export* endpoint. Copyleaks POSTs each result to our endpoints, then sends an `export-completed` webhook. The export endpoint is limited to 5 calls per 15 minutes per scan.
3. **Copyleaks webhook verification** is not HMAC-signed. The documented mechanisms are SSL client certificates, a secret in `developerPayload`, and custom headers (`statusHeaders`). We use a per-scan random secret in `developerPayload` and in a custom header, checked in constant time.
4. **The GPTZero response schema is only partly confirmed** in the public docs: `documents[].predicted_class` (`human` | `ai` | `mixed`), `class_probabilities` (`human`, `ai`, `mixed`), `confidence_category`, `result_message`, and the top-level `version`. The sentence-level and paragraph-level fields are not listed on the pages we read. The adapter parses them only if they are present, and marks them *unverified* until a real API response is captured with a live key.
5. **GPTZero limit:** 150,000 characters on API plans (HTTP 400 above that). No minimum length is documented.

## 4. Risks and constraints

| Risk | Mitigation |
|---|---|
| No API credentials available yet | All provider features report `unavailable: missing credentials`. No scores are ever simulated. |
| Copyleaks needs a public webhook URL | `PUBLIC_BASE_URL` config. Without it the plagiarism provider reports `unavailable`. Local development can use a tunnel (e.g. cloudflared). |
| In-memory job store does not survive restarts or scale across processes | Acceptable for the MVP and documented. The store sits behind an interface so it can be swapped for Redis. |
| AI detection can produce false positives | The UI and report carry a mandatory limitations notice. The AI result is never shown as proof. |
| Third-party transmission of user text | Explicit per-request consent (`consent.external_providers`). Without it, only local analysis runs. |


## 5. Update — 2026-12-09: Groq integration audit

- **Existing architecture reused:** provider adapter pattern (`app/providers/*`), shared `request_with_retry`, `UsageTracker`, job store, router dependencies (`internal_auth`, `rate_limited`) and the Next.js allowlisted proxy.
- **Added:** `app/providers/groq.py`, `app/engines/assist.py`, `app/routers/groq.py`, the `AssistPanel` frontend component and a PDF summary section.
- **Defect found and fixed during the e2e run:** a blank `KEY=` in `.env` produced an *empty* `SecretStr` rather than `None`, so an unset `TURNSTILE_SECRET_KEY` caused human verification to be enforced. All blank secrets are now treated as unset (regression test added).
- **Not changed:** the AI-detection module still reports the GPTZero adapter's status (unconfigured). Groq is never used as a detector. Changing that module's wording to "No validated AI detector configured" belongs to the PLAGIX rebrand phase.


## 6. Update — 2026-12-09: free-first plagiarism check

- The plagiarism module previously reported `unavailable` without Copyleaks. It now discovers sources through Tavily (web) and OpenAlex (academic abstracts), then compares passages locally.
- Copyleaks is still used automatically if it is ever configured (paid; requires approval).
- **Defect found and fixed:** httpx INFO logs exposed OpenAlex request URLs, including the API key and searched sentences. Fixed by setting those loggers to WARNING, with a regression test.
- **Environment note:** Vitest 5 fails ("Cannot read properties of undefined (reading 'config')") when started from a lower-case `c:` drive path on Windows. Run it from the upper-case path `C:/plagix/frontend`.
