# ENVIRONMENT VARIABLES

Secrets go only in `backend/.env` (git-ignored) or the host's secret store. Never put a secret in a `NEXT_PUBLIC_` variable: those are embedded in the browser bundle. A blank value (`KEY=`) means "not configured".

## Backend (`backend/.env`)

| Variable | Purpose | Required | Default | Secret |
|---|---|---|---|---|
| `ENVIRONMENT` | `production` disables /docs and adds HSTS | no | development | no |
| `PUBLIC_BASE_URL` | Public HTTPS URL of the backend (Copyleaks webhooks) | for Copyleaks | — | no |
| `CORS_ORIGINS` | Allowed browser origins (comma-separated) | no | http://localhost:3000 | no |
| `INTERNAL_API_KEY` | Required `X-API-Key` on /api/* when set; the frontend proxy sends it | recommended in prod | — | **yes** |
| `MAX_UPLOAD_BYTES`, `MAX_TEXT_CHARS`, `MIN_TEXT_WORDS`, `RATE_LIMIT_PER_MINUTE`, `JOB_TTL_SECONDS` | Limits and retention | no | 10 MB, 150000, 20, 20, 3600 | no |
| `ENABLE_GROQ` | Turns on AI-assisted explanations | no | false | no |
| `GROQ_API_KEY` | Groq API key | if Groq is enabled | — | **yes** |
| `GROQ_API_BASE_URL` | Groq OpenAI-compatible base URL (HTTPS enforced) | no | https://api.groq.com/openai/v1 | no |
| `GROQ_MODEL` | Model id; must be in Groq's live model list | if Groq is enabled | — | no |
| `GROQ_TIMEOUT_SECONDS`, `GROQ_MAX_RETRIES` | Request timeout and retries (transient errors only) | no | 30, 2 | no |
| `GROQ_MAX_INPUT_WORDS` | Maximum excerpt words sent per request | no | 5000 | no |
| `GROQ_MAX_OUTPUT_TOKENS` | `max_completion_tokens` per explanation | no | 700 | no |
| `ENABLE_COPYLEAKS`, `ENABLE_GPTZERO` | Paid providers. Keys alone never activate them; the flag must be `true` | no | false | no |
| `COPYLEAKS_EMAIL`, `COPYLEAKS_API_KEY` | Copyleaks (paid; disabled until approved) | no | — | key **yes** |
| `COPYLEAKS_SANDBOX`, `COPYLEAKS_SCAN_TIMEOUT_SECONDS` | Copyleaks options | no | false, 900 | no |
| `AI_DETECTION_PROVIDER`, `GPTZERO_API_KEY` | AI detector (paid; disabled until approved) | no | gptzero, — | key **yes** |
| `ORIGINALITY_API_KEY`, `WINSTON_API_KEY` | Interfaces only | no | — | **yes** |
| `CROSSREF_MAILTO` | Crossref polite-pool contact | no | — | no |
| `LANGUAGETOOL_API_URL`, `LANGUAGETOOL_USERNAME`, `LANGUAGETOOL_API_KEY` | Grammar provider | no | — | key **yes** |
| `TURNSTILE_SECRET_KEY` | Cloudflare Turnstile verification; enforced only when set | recommended in prod | — | **yes** |
| `ENABLE_TAVILY_SEARCH` | Web source discovery for the plagiarism check (used when Copyleaks is not configured) | no | false | no |
| `TAVILY_API_KEY` | Tavily API key | if Tavily is enabled | — | **yes** |
| `TAVILY_MONTHLY_CREDIT_LIMIT` | Searches stop when Tavily's reported plan usage reaches this | no | 1000 | no |
| `TAVILY_MAX_QUERIES_PER_CHECK`, `TAVILY_RESULTS_PER_QUERY` | Sentences searched per analysis (1 credit each), results per search | no | 6, 5 | no |
| `ENABLE_OPENALEX` | Academic source discovery (titles + abstracts) | no | false | no |
| `OPENALEX_API_KEY` | OpenAlex key (sent as a query parameter; httpx URL logging is disabled for this reason) | recommended | — | **yes** |
| `OPENALEX_MAX_QUERIES_PER_CHECK`, `OPENALEX_RESULTS_PER_QUERY` | Academic searches per analysis, results per search | no | 3, 5 | no |
| `SOURCE_MAX_CHARS`, `SOURCE_SEARCH_TIMEOUT_SECONDS` | Max characters compared per source page; per-search timeout | no | 60000, 25 | no |

Tests: `RUN_LIVE_TESTS=1` enables the opt-in live smoke tests (`backend/tests/test_live.py`).

## Frontend (`frontend/.env.local`)

| Variable | Purpose | Secret |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | Optional compatible remote API. Leave unset for browser-only local analysis. | no |
| `NEXT_PUBLIC_SITE_URL` | Canonical site URL; set to `https://plagix.sortstoolstack.in` for production. | no |
| `NEXT_PUBLIC_CONTACT_EMAIL` | Contact address shown on the site | no |
| `NEXT_PUBLIC_TURNSTILE_SITE_KEY` | Optional Turnstile site key used with a configured remote API. | no |
| `NEXT_PUBLIC_ADSENSE_CLIENT_ID` | Optional AdSense publisher ID. Keep unset to disable ads. | no |
| `NEXT_PUBLIC_ADSENSE_CLIENT` | Legacy alias for the publisher ID. | no |
| `NEXT_PUBLIC_ADSENSE_SLOT_HOME_MID`, `NEXT_PUBLIC_ADSENSE_SLOT_TOOL` | Optional numeric AdSense slot IDs. Ads render only with a valid ID and slot. | no |

Do not place secrets in `NEXT_PUBLIC_` variables; values are embedded in the static browser bundle.
