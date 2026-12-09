# DEVELOPMENT CHECKLIST & PROGRESS REPORT

Last updated: 2026-12-09

Status legend: **Done** (implemented and verified by automated tests), **Partial**, **Awaiting credentials**, **Awaiting subscription**, **Not implemented**, **Verified in production**.

No item is **Verified in production** yet: nothing has been deployed, and no provider has been called with real credentials.

## Verification run (local, 2026-12-09)

| Suite | Result |
|---|---|
| Backend pytest: unit, mocked-provider integration, security | **76 passed** |
| Frontend Vitest (unit) | **7 passed** |
| Frontend Playwright E2E: real backend, production build, no mocks | **10 passed** (desktop and mobile) |
| `tsc --noEmit`, ESLint | clean |
| `next build` (production) | success, 21 routes |
| Live Crossref DOI lookup | verified (10.1038/nature14539 resolved and matched) |

## Phase status

| Phase | Item | Status | Notes |
|---|---|---|---|
| 01 | Repository audit and plan docs | **Done** | Greenfield repo. See PROJECT_AUDIT.md |
| 02 | Design system, light/dark themes, responsive layout | **Done** | Screens checked visually in light, dark and mobile views |
| 02 | Homepage (hero, editor, upload, features, how it works, formats, privacy, FAQ) | **Done** | No testimonials or invented statistics |
| 03 | FastAPI backend, Next.js App Router frontend | **Done** | |
| 03 | Background jobs | **Partial** | In-process asyncio tasks plus an in-memory TTL store. Single worker only; Redis or a queue is needed to scale |
| 03 | Supabase (accounts, billing, history) | **Not implemented** | Design only (IMPLEMENTATION_PLAN.md) |
| 04 | Copyleaks adapter (login, submit, webhooks, export, errors, limits, timeout, usage) | **Awaiting credentials** | Built against the documented schema and tested with mocked transports. A real scan needs `COPYLEAKS_*` keys and a public HTTPS `PUBLIC_BASE_URL` |
| 04 | Copyleaks status polling | **Not possible** | No status endpoint is documented. A server-side timeout is the fallback |
| 04 | Copyleaks webhook SSL client-certificate check | **Not implemented** | Per-scan secret in header and `developerPayload` is enforced |
| 04 | GPTZero adapter | **Awaiting credentials** | Sentence and paragraph fields are **unverified** until a real response is captured |
| 04 | Originality.ai / Winston AI | **Not implemented** | Interfaces only. They report "unavailable" |
| 04 | Brave Search, OpenAlex, Semantic Scholar | **Not implemented** | |
| 04 | Google Cloud Vision OCR | **Not implemented** | Scanned PDFs are detected and flagged |
| 04b | Groq AI-assisted explanations (adapter, grounded prompts, output validation, consent, 3 endpoints, UI panel, PDF summary) | **Verified (live)** | Live completion succeeded 2026-12-09 with `openai/gpt-oss-20b`. Mocked tests cover every failure mode |
| 04c | Free-first plagiarism check: Tavily web search + OpenAlex abstracts → local passage comparison (sources, per-source %, side-by-side passages, coverage, credit guard, PDF) | **Verified (live)** | Live 2026-12-09: 3 web + 2 academic searches, 25 sources compared, real matches (archives.gov, OpenAlex DOIs). 15 mocked tests |
| 05 | Normalization, segmentation, n-gram, winnowing, TF-IDF cosine, near-duplicates | **Done** | |
| 05 | Separate metrics with no double counting | **Done** | Tested |
| 06 | AI result categories mapped from provider output only | **Done** | Unknown or missing class maps to Inconclusive |
| 06 | Evaluation harness (precision, recall, F1, FPR, FNR, Brier, ECE; by language, genre and length) | **Done** | `backend/eval` |
| 06 | Evaluation results | **Awaiting credentials + dataset** | A labelled dataset with real provenance is required. None is bundled |
| 07 | PDF, DOCX and TXT extraction; signature, size and corruption checks; macro and XXE safety | **Done** | In memory only; no temp files |
| 07 | Upload progress, drag and drop | **Done** | |
| 08 | Orchestrator: independent parallel modules, partial-failure handling | **Done** | Tested: AI succeeds while plagiarism fails |
| 09 | Results dashboard, highlighting, source table, provider status | **Done** | |
| 10 | Local writing checks (readability, long sentences, repetition) | **Done** | |
| 10 | LanguageTool grammar | **Awaiting configuration** | Tested with a mock. Set `LANGUAGETOOL_API_URL` |
| 10 | Citations: DOI detection, APA/MLA/Chicago patterns, missing or uncited references, Crossref | **Done** | Pattern checks only, and labelled as such |
| 11 | PDF report, print, copy summary | **Done** | Helvetica cannot render non-Latin scripts; embed a Unicode font for multilingual reports |
| 12 | Privacy: no stored files, no logged text, per-request consent, TTL purge, delete | **Done** | |
| 12 | Rate limiting, size limits, safe errors, security headers, CSP | **Done** | The limiter is per-process |
| 12 | Turnstile | **Awaiting credentials** | Enforced only when a secret is set |
| 13 | All specified endpoints | **Done** | `/api/plagiarism/check` is asynchronous: an alias of `/submit` |
| 14 | `.env.example` files, provider health check | **Done** | Added `LANGUAGETOOL_USERNAME`, `LANGUAGETOOL_API_URL`, `PUBLIC_BASE_URL`, `INTERNAL_API_KEY`, `CROSSREF_MAILTO` |
| 15 | 16 SEO pages, metadata, canonical URLs, sitemap, robots, Open Graph, JSON-LD, breadcrumbs | **Done** | No OG images yet. Legal pages are drafts that **need legal review** and operator details |
| 16 | Ad slot component (disabled), plan structure | **Partial** | No billing. Pricing and plan limits are not defined |
| 17 | Unit, integration, E2E and security tests | **Done** | Provider integrations are tested with mocks only |
| 18 | Backend Dockerfile, env templates | **Partial** | No hosting chosen yet. Error monitoring and alerting are not set up |
| 18 | Production deployment and live API verification | **Not done** | |

## Next steps (in order)
1. Obtain Copyleaks (sandbox first) and GPTZero keys. Deploy the backend behind HTTPS. Run one real scan each, and capture the response shapes into fixtures and tests. Then mark the GPTZero sentence schema as verified.
2. Choose hosting: for example Vercel for the frontend, plus a container host for the backend with a single worker. Set `INTERNAL_API_KEY` in both services.
3. Get the privacy policy, terms and disclaimer reviewed legally, and add operator details.
4. Add Redis-backed job storage and rate limiting before running more than one backend worker.
5. Add OCR (Google Cloud Vision) and Unicode font embedding in PDF reports.
6. Build a labelled evaluation dataset and publish the measured false-positive rate.
