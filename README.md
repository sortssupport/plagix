# PLAGIX Plagiarism & AI Detector

Plagiarism detection (Copyleaks), AI-writing detection (GPTZero), local duplicate and reference comparison, grammar checks (LanguageTool), citation checks (Crossref) and PDF reports.

The tool never fabricates results. A check that is not configured, not consented to, failed or timed out is reported as such, without a score.

```
backend/    FastAPI (Python 3.12): providers, engines, orchestrator, reports
frontend/   Next.js 16 App Router + Tailwind: UI, SEO pages, same-origin API proxy
*.md        audit, plan, provider integration notes, progress checklist
```

## Run locally

```bash
# Backend
cd backend
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                                 # all keys optional
uvicorn app.main:app --port 8000

# Frontend (second terminal)
cd frontend
npm install
cp .env.example .env.local
npm run dev                                          # http://localhost:3000
```

Without provider keys, the local checks work: duplicates, reference comparison, readability and citation patterns. External checks show "Unavailable".

**Copyleaks** delivers results only through webhooks, so the backend needs a public HTTPS URL (`PUBLIC_BASE_URL`). For local development, use a tunnel, for example `cloudflared tunnel --url http://localhost:8000`. Use `COPYLEAKS_SANDBOX=true` while testing.

## Tests

```bash
cd backend && .venv/Scripts/python -m pytest          # unit + integration (mocked providers) + security
cd frontend && npm test                               # Vitest
cd frontend && npm run build && npm run test:e2e      # Playwright: real backend, no mocks
```

## Deploy

- **Backend:** `backend/Dockerfile`. Run **one worker**: the MVP job store is in memory. Serve it over HTTPS. Set `ENVIRONMENT=production`, `INTERNAL_API_KEY`, `PUBLIC_BASE_URL`, `CORS_ORIGINS`, and `FORWARDED_ALLOW_IPS` set to the proxy's IP.
- **Frontend:** any Next.js host. Set `BACKEND_URL`, `INTERNAL_API_KEY` (same value as the backend) and `NEXT_PUBLIC_SITE_URL`.
- Health: `GET /api/health`. Provider configuration: `GET /api/health/providers?deep=true` with `X-API-Key`. Usage counters: `GET /api/admin/usage`.

See [DEVELOPMENT_CHECKLIST.md](DEVELOPMENT_CHECKLIST.md) for what is verified and what is still pending.
