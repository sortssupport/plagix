# API INTEGRATION — Provider reference

Every field listed here was taken from the providers' official documentation on 2026-12-09. Items marked **UNVERIFIED** could not be confirmed from the public docs. The code treats them as optional and must check them against a real response before they are relied on.

---

## Copyleaks (primary plagiarism) — https://docs.copyleaks.com/

### Authentication
- `POST https://id.copyleaks.com/v3/account/login/api`
- Body: `{"email": "...", "key": "<uuid api key>"}`
- Response: `access_token`, `.issued`, `.expires` (ISO-8601). The token is valid for **48 h**.
- Limit: 12 logins / 15 min per IP and per account, so **the token is cached** until shortly before `.expires`.
- Later calls send `Authorization: Bearer <token>`.

### Submit scan
- `PUT https://api.copyleaks.com/v3/scans/submit/file/{scanId}`, which returns `201` with no body.
- `scanId`: 3–36 chars, `[a-z0-9!@$&=_()';:.,~-]`. Must not contain `g(o|0)+gle`. We generate `s` + 32 lowercase hex characters.
- Body used:
  ```json
  {
    "base64": "<base64 of UTF-8 text>",
    "filename": "document.txt",
    "properties": {
      "action": 0,
      "sandbox": false,
      "expiration": 1,
      "developerPayload": "<per-scan secret>",
      "webhooks": {
        "status": "https://<PUBLIC_BASE_URL>/api/webhooks/copyleaks/{STATUS}/<scanId>",
        "statusHeaders": [["X-Plagix-Webhook-Token", "<per-scan secret>"]]
      },
      "scanning": {"internet": true},
      "indexing": {"copyleaksDb": false},
      "exclude": {"quotes": false, "citations": false, "references": false}
    }
  }
  ```
  `expiration: 1` (hour) keeps provider-side retention as short as the API allows. Valid values are 1–2880. `indexing.copyleaksDb: false` is set explicitly so user documents are never added to the shared Copyleaks database (the docs do not state its default).

### Webhooks (`{STATUS}` = `completed` | `error` | `creditschecked` | `indexed`)
- Completed payload fields used: `status` (0), `developerPayload`, `scannedDocument.{scanId,totalWords,totalExcluded,credits}`, `results.score.{identicalWords,minorChangedWords,relatedMeaningWords,aggregatedScore}`, and `results.internet[]` / `results.database[]` / `results.batch[]` / `results.repositories[]`, each with `{id,title,introduction,matchedWords,url?,metadata?}`.
- Error payload: `status` (1), `error.{type,id,code,message}`.
- **No scan-status GET endpoint is documented.** The fallback is a timeout on our side (`COPYLEAKS_SCAN_TIMEOUT_SECONDS`).

### Verification
- No HMAC signature exists. We use:
  1. a random 32-byte secret per scan, sent as `developerPayload` and as a custom status header;
  2. a constant-time comparison on every webhook;
  3. the `scanId` in the path, which must match a pending job.
- Optional hardening (documented, not implemented in the MVP): validate the SSL client certificate thumbprints from `GET https://api.copyleaks.com/v2/security/client-certificates`. This requires TLS termination that forwards client certs.

### Matched passages (export)
- `POST https://api.copyleaks.com/v3/downloads/{scanId}/export/{exportId}`, which returns `204`.
- Body: `completionWebhook`, `completionWebhookHeaders`, `maxRetries`, and `results[]` = `{id, endpoint, verb:"POST", headers}`.
- Each result is POSTed to our endpoint with this shape: `statistics.{identical,minorChanges,relatedMeaning}`, `text.comparison.{identical,minorChanges,relatedMeaning}.{source,suspected}.chars.{starts,lengths}`.
- We use `suspected.chars` offsets to highlight passages in the submitted text.
- Limit: 5 exports / 15 min per scan. We call export once.

### Rate limits
- 600 req/min per account, and HTTP 429 above it. We back off exponentially.

### AI detection alternative (Writer Detector) — not enabled by default
- `POST https://api.copyleaks.com/v2/writer-detector/{scanId}/check`, body `{text (255–100000 chars), sandbox, language?, sensitivity}`.
- The meaning of the `classification` integer is **UNVERIFIED**, so no adapter is built until it is documented.

---

## GPTZero (primary AI detection) — https://docs.gptzero.me/

- `POST https://api.gptzero.me/v2/predict/text`
- Headers: `x-api-key: <key>`, `Content-Type: application/json`
- Body: `{"document": "<text>"}`
- Errors: 401 (missing or expired key), 403 (unrecognized key), 400 (over the 150,000-character plan limit), 429 `out_of_credits`, 504 (timeout).
- Key test: `GET https://api.gptzero.me/v3/usage-stats` (used by the health check).

### Response fields
| Field | Status |
|---|---|
| `version` | confirmed |
| `documents[].predicted_class` (`human`/`ai`/`mixed`) | confirmed |
| `documents[].class_probabilities.{human,ai,mixed}` (0–1) | confirmed |
| `documents[].confidence_category` (e.g. `high`) | confirmed (other values **UNVERIFIED**) |
| `documents[].result_message` | confirmed |
| `documents[].sentences[]` (`sentence`, `generated_prob`, `highlight_sentence_for_ai`) | **UNVERIFIED**. Parsed only if present |
| `documents[].paragraphs[]` (`start_sentence_index`, `num_sentences`, `completely_generated_prob`) | **UNVERIFIED**. Parsed only if present |

### Classification mapping (no invented classes)
| GPTZero `predicted_class` | PLAGIX category |
|---|---|
| `ai` | AI-like patterns detected |
| `human` | Human-like patterns detected |
| `mixed` | Mixed writing patterns |
| missing or unknown | Inconclusive |

`confidence_category` is shown exactly as the provider returns it. It is not reinterpreted.

---

## Alternative providers (interfaces only, disabled)
- **Originality.ai** (https://docs.originality.ai/) and **Winston AI** (https://winstonai.ai/api-docs): adapter classes exist. They raise `ProviderUnavailable("not implemented")` until their current docs are verified and a key is configured. Only one AI provider is active at a time (`AI_DETECTION_PROVIDER`).

## Supporting providers
| Provider | Use | Auth | Status |
|---|---|---|---|
| Crossref REST `https://api.crossref.org/works/{doi}` | DOI metadata verification | none (optional `CROSSREF_MAILTO` for the polite pool) | implemented |
| LanguageTool `POST {LANGUAGETOOL_API_URL}/v2/check` (form: `text`, `language`, optional `username` + `apiKey`) | grammar and spelling | optional | implemented. Premium needs **both** `LANGUAGETOOL_USERNAME` and `LANGUAGETOOL_API_KEY` |
| OpenAlex, Semantic Scholar, Brave Search | supplementary discovery | keys optional | planned (later phase). These do **not** replace licensed plagiarism databases |
| Google Cloud Vision | OCR for scanned PDFs | service account | planned. Scanned PDFs are detected and reported as "OCR unavailable" until then |
| Cloudflare Turnstile | abuse prevention | site + secret key | verification implemented server-side, enforced when the secret is configured |

---

## Live key verification — 2026-12-09 (PLAGIX free-first providers)

Keys are stored only in `backend/.env` (git-ignored). Each check used a minimal request:

| Provider | Request | Result |
|---|---|---|
| Groq | `GET https://api.groq.com/openai/v1/models` (Bearer) | 200: 11 models available on the free tier |
| OpenAlex | `GET https://api.openalex.org/works?search=…&per_page=1&api_key=…` | 200. Rate headers: `x-ratelimit-limit: 10000` credits/day, a search costs **10 credits** (`x-ratelimit-cost-usd: 0.001`), daily free budget `x-ratelimit-limit-usd: 1` |
| Tavily | `GET https://api.tavily.com/usage` (Bearer, no credit cost) | 200: plan "Researcher", `plan_usage 0 / plan_limit 1000` |
| Turnstile | — | not tested: no keys provided yet |

Notes for adapters:
- Read the OpenAlex `x-ratelimit-*` headers on each response to track the daily budget.
- Poll Tavily `/usage` to monitor credits instead of counting them locally only.
- Groq is a general LLM API, **not** an AI-content detector. Use it only for query and keyphrase generation and for clearly labelled explanations, never for AI-likelihood scores.


---

## Groq: AI-assisted explanations (integrated 2026-12-09)

Docs read: console.groq.com/docs (api-reference, models, rate-limits, errors, your-data, deprecations).

| Item | Verified value |
|---|---|
| Endpoint | `POST https://api.groq.com/openai/v1/chat/completions` (OpenAI-compatible) |
| Auth | `Authorization: Bearer GROQ_API_KEY`, backend only |
| Model check | `GET https://api.groq.com/openai/v1/models`. Active ids are cached for 10 minutes |
| Model | `openai/gpt-oss-20b`: listed as production, present and `active` in the live list. The Llama 3.x models are past their shutdown dates according to the deprecations page |
| Request fields used | `model`, `messages` (system + user), `temperature 0.2`, `max_completion_tokens` (`max_tokens` is deprecated), `stream false`, `reasoning_effort "low"` (gpt-oss) |
| Response fields used | `choices[0].message.content`, `choices[0].finish_reason`, `model`, `usage.prompt_tokens`, `usage.completion_tokens`, `x_groq.id` |
| Errors | body `{"error": {"message", "type"}}`. We map 401/403 to an invalid key, 404 (or 400 mentioning a model) to an invalid model, 413, 429 (retry with `retry-after`), 498 (capacity) and 5xx (retried). Only HTTP status and message are documented, with no error codes |
| Rate-limit headers | `x-ratelimit-remaining-requests` (per day), `x-ratelimit-remaining-tokens` (per minute), plus reset headers. Shown in the status endpoint |
| Free-tier limits (docs table) | gpt-oss-20b: 30 RPM, 1K RPD, 8K TPM, 200K TPD |
| Data (from Groq's your-data page) | Not retained by default for inference. May be logged for up to 30 days for reliability or abuse investigation. Stored in US GCP. The docs say nothing about training use |

**Live test (2026-12-09):**
- `RUN_LIVE_TESTS=1 pytest tests/test_live.py`: model list confirmed and one completion returned 200 (`finish_reason=stop`, 82 prompt and 18 completion tokens). Headers showed `remaining-requests 999`, which matches the 1K-per-day limit, and `remaining-tokens 7718` of 8K per minute.
- A full UI run with sample text produced three grounded explanations: findings, improvements and the report summary. 55 excerpt words were sent for improvements, and no document text appeared in the server logs.

**How the output stays grounded (`app/engines/assist.py`):**
- The model gets a JSON fact set built only from **completed** results, never the whole document.
- Excerpts are limited to flagged spans: at most 300 characters each, 15 excerpts, and `GROQ_MAX_INPUT_WORDS` in total.
- Any URL, DOI or percentage in the output that is not in the fact set is removed, with a warning.
- AI-authorship phrases are removed. Markdown emphasis is stripped.
- Results are cached per job and feature, with at most 12 calls per job.

**Limitations:**
- The output can still contain mistakes in wording.
- The free tier's 8K tokens per minute limits how large the excerpts can be.
- Model availability can change. Re-check `GET /api/health/providers?deep=true`.


---

## Free-first plagiarism check: Tavily + OpenAlex (integrated 2026-12-09)

When Copyleaks is not configured, the plagiarism module runs `app/engines/sources.py`:
1. Up to `TAVILY_MAX_QUERIES_PER_CHECK` distinctive sentences (10 or more words, cut to 32 words, spread across the document, citation-like lines skipped) are chosen. **Only these sentences leave the server.**
2. **Tavily** `POST https://api.tavily.com/search` with Bearer auth and `search_depth:"basic"` (1 credit), `max_results` 5 and `include_raw_content:"text"`. Tavily returns the page text, so PLAGIX never downloads arbitrary URLs itself, which avoids SSRF.
   - Errors: 401 means an invalid key; 432 and 433 mean the plan limit was reached. 429 and 5xx are retried once.
   - `GET /usage` is free. It is read (cached 60 s) before each check, and searches stop at `TAVILY_MONTHLY_CREDIT_LIMIT`.
3. **OpenAlex** `GET https://api.openalex.org/works?search=…&select=…&api_key=…` returns titles and `abstract_inverted_index`, which is rebuilt into plain text. Only abstracts are available, never full papers.
4. Every returned page and abstract is compared locally with the **full** document by the existing engine: exact passages of 8 or more words, and near-duplicate sentences with TF-IDF cosine of at least 0.80. A source is reported only if it shares 8 or more matched words.
5. Numbers in the report:
   - `external_similarity_percent` = union of matched words ÷ document words.
   - `academic_similarity_percent` = the same, over OpenAlex sources only.
   - Per source: its matched words and percentage.
   - `coverage` records how many sentences were searched, how many searches ran and how many sources were compared.
   - Nothing is estimated. A source the searches did not return cannot match, and the report says so.

**Live verification (2026-12-09):**
- `RUN_LIVE_TESTS=1 pytest tests/test_live.py` covered 3 Tavily searches, 2 OpenAlex searches and 25 sources compared.
- The text was the Declaration of Independence opening, the published Transformer abstract and one original sentence. Result: 86.9% similarity; only the original sentence did not match.
- Sources found: archives.gov (49%), plus OpenAlex works with real DOIs.
- Every reported passage was checked to occur verbatim in its source text.
- Tavily plan usage was 0 of 1000 before the test runs.

**Security fix found during the live test:** httpx logs full request URLs at INFO. OpenAlex URLs contain the API key and the searched sentence. The `httpx` and `httpcore` loggers are now set to WARNING in `app/providers/base.py`, and a regression test asserts that no key or document text appears in the logs.

**Limitations:**
- This is a sampling approach. With 6 searches per check, long documents are only partly covered.
- Paraphrase beyond near-duplicate sentences is not detected.
- Paywalled pages, and pages Tavily does not index, cannot be matched.
- Academic matching covers abstracts only.
- Tavily's free plan allows 1000 credits a month, which is about 160 checks at 6 searches each.
