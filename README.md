# PLAGIX Private Text Checker

PLAGIX statically exports a browser-based text comparison and writing-checking app. Supported documents are read locally; text is compared only with references supplied by the user. It does not claim internet-wide plagiarism coverage or provide an AI-authorship verdict.

The frontend is configured for a 100% static export and can be deployed to Cloudflare Pages without a server-side runtime. The legacy FastAPI backend remains in the repository but is not required by the default frontend.

```
backend/    FastAPI (Python 3.12): optional/legacy API implementation
frontend/   Next.js 16 App Router + Tailwind: browser-only UI and static export
*.md        audit, plan, provider integration notes, progress checklist
```

## Run locally

```bash
# Node.js 22.23.4 (see .node-version)
cd frontend
npm ci
npm run dev                                          # http://localhost:3000
```

The default analyzer runs in local browser mode. It supports text, Markdown, CSV, JSON, HTML and DOCX files; PDF text can be copied into the editor. Set `NEXT_PUBLIC_API_BASE_URL` only when intentionally connecting a compatible remote API.

## Tests

```bash
cd frontend
npm run typecheck
npm run lint
npm test
# PowerShell
$env:NEXT_PUBLIC_SITE_URL = "https://plagix.sortstoolstack.in"
npm run build
```

## Deploy

- **Cloudflare Pages:** build from `frontend/` using `npm run build`; publish `frontend/out`. Configure `NEXT_PUBLIC_SITE_URL=https://plagix.sortstoolstack.in`.
- **Security and SEO:** Cloudflare applies `frontend/public/_headers` and serves the exported `robots.txt`, `sitemap-index.xml`, `sitemap-0.xml`, and `404.html`.
- **Ads:** AdSense stays disabled unless both a publisher ID and numeric ad-slot ID are configured. Add the real publisher record to `frontend/public/ads.txt` after approval.

See [DEVELOPMENT_CHECKLIST.md](DEVELOPMENT_CHECKLIST.md) for what is verified and what is still pending.
