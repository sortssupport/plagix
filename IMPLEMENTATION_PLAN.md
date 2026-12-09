# IMPLEMENTATION PLAN

## Architecture

```
plagix/
├── backend/                 Python 3.12 · FastAPI
│   ├── app/
│   │   ├── main.py          app factory, middleware (size limit, rate limit, security headers)
│   │   ├── config.py        pydantic-settings; all secrets are server-side only
│   │   ├── security.py      rate limiter, internal API key, Turnstile verification
│   │   ├── jobs.py          in-memory TTL job store (interface → Redis later)
│   │   ├── orchestrator.py  unified analysis: providers run independently, in parallel
│   │   ├── models.py        unified response schema
│   │   ├── text/            normalize, segment, stats
│   │   ├── engines/         local similarity (n-gram, winnowing, TF-IDF cosine), citations
│   │   ├── documents/       signature-validated PDF/DOCX/TXT extraction
│   │   ├── providers/       copyleaks, gptzero, languagetool, crossref, originality*, winston*
│   │   ├── reports/         PDF report generation
│   │   └── routers/         API endpoints (Phase 13)
│   └── tests/               pytest (unit + mocked-provider integration)
├── frontend/                Next.js App Router · TypeScript · Tailwind
└── *.md                     audit, plan, integration, checklist, progress
```

Key decisions:
- **No database** in the MVP. Jobs live in memory with a TTL (default 1 h), and text is purged when the TTL expires. Supabase is designed for later (see the final section).
- **Text is never logged.** The logging filter and error handlers never include request bodies.
- **Provider calls only with consent.** The `consent.external_providers` flag must be true, otherwise only local engines run.
- **No fabricated output.** A provider that is unavailable, fails or times out returns a typed `ProviderStatus` (`unavailable` | `failed` | `timeout` | `pending` | `completed`) and *no score*.
- **Metrics are kept separate:** `external_similarity` (Copyleaks internet), `academic_similarity` (Copyleaks database/repositories, only when the subscription covers it), `local_similarity` (against user-supplied reference texts) and `internal_duplication` (repeated passages within the document). They are never summed.
- **Document extraction** happens on the backend, with magic-byte validation and size limits. DOCX is parsed as a ZIP with XML only, so macros are never executed. The brief's PDF.js and Mammoth stack is used client-side only for *preview*, if that is added later. The backend is the single source of truth for extracted text.

## Phase order

| # | Phase | Deliverable |
|---|---|---|
| 01 | Audit | this document set |
| 03 | Backend skeleton | config, security middleware, job store, health |
| 05 | Local engine | normalization, segmentation, n-gram, winnowing, TF-IDF cosine, internal duplication, with unit tests |
| 07 | Document engine | PDF/DOCX/TXT extraction, signature checks, scanned-PDF detection, with tests |
| 04/06 | Providers | Copyleaks (submit, webhook, export), GPTZero, with mocked-transport tests |
| 10 | Grammar/citations | LanguageTool, DOI and citation-style checks, Crossref |
| 08 | Orchestrator | `/api/analyze` and job tracking with partial-failure handling |
| 13/14 | Endpoints/config | all routes, `.env.example`, provider health checks |
| 11 | Reports | PDF report built from completed results only |
| 02/09 | Frontend | design system, homepage, analyzer, results dashboard |
| 15 | SEO | pages, metadata, sitemap, robots, JSON-LD |
| 16 | Monetization | ad slot component (disabled), plan definitions (inactive) |
| 17 | QA | Vitest, Playwright, security tests |
| 18 | Deployment | Dockerfile, deployment guide. Production verification needs real credentials and hosting |
| 06b | AI evaluation | evaluation harness. Metrics need a live GPTZero key and a labelled dataset |

## Future Supabase design (not built)
Tables: `profiles(id, plan, created_at)`, `usage(user_id, period, scans, words)`, `scans(id, user_id, created_at, word_count, summary_json)` (summary only, never the full text unless the user opts in), `subscriptions(user_id, provider_ref, status)`, `preferences(user_id, json)`. Row Level Security on all tables. The service-role key is used only on the backend.
