import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

// E2E runs the REAL backend (no provider credentials => providers report "unavailable"/"not run")
// and the production Next.js build. Nothing is mocked.
const BACKEND_PORT = 8799;
const WEB_PORT = 3100;
const backendDir = path.resolve(__dirname, "../backend");
const python =
  process.platform === "win32" ? path.join(backendDir, ".venv", "Scripts", "python.exe") : path.join(backendDir, ".venv", "bin", "python");

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  fullyParallel: false,
  workers: 1,
  globalSetup: "./e2e/global-setup.ts",
  use: { baseURL: `http://127.0.0.1:${WEB_PORT}`, trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] }, grepInvert: /@mobile/ },
    { name: "mobile", use: { ...devices["Pixel 7"] }, grep: /@mobile/ },
  ],
  webServer: [
    {
      command: `"${python}" -m uvicorn app.main:app --port ${BACKEND_PORT}`,
      cwd: backendDir,
      url: `http://127.0.0.1:${BACKEND_PORT}/api/health`,
      // Automated runs never call real providers or Turnstile (live tests are opt-in, backend side).
      // Build the frontend for E2E without the site key:  NEXT_PUBLIC_TURNSTILE_SITE_KEY= npm run build
      env: {
        RATE_LIMIT_PER_MINUTE: "1000",
        CORS_ORIGINS: `http://127.0.0.1:${WEB_PORT}`,
        ENABLE_GROQ: "false",
        ENABLE_TAVILY_SEARCH: "false",
        ENABLE_OPENALEX: "false",
        ENABLE_COPYLEAKS: "false",
        ENABLE_GPTZERO: "false",
        TURNSTILE_SECRET_KEY: "",
      },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: `npx next start -p ${WEB_PORT}`,
      url: `http://127.0.0.1:${WEB_PORT}`,
      env: { BACKEND_URL: `http://127.0.0.1:${BACKEND_PORT}` },
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
