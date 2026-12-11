import { expect, test } from "@playwright/test";
import path from "node:path";

const FIX = path.resolve(__dirname, ".fixtures");
const ESSAY =
  "Renewable energy adoption has accelerated across many countries during the last decade. " +
  "Solar and wind installations became significantly cheaper because of manufacturing scale. " +
  "Renewable energy adoption has accelerated across many countries during the last decade. " +
  "Grid operators now invest in storage to balance variable generation throughout the day.";

test("paste text, analyse without consent: local results shown, external checks marked not run", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Paste your text").fill(ESSAY);
  const expectedWords = ESSAY.split(/\s+/).filter(Boolean).length;
  await expect(page.getByText(/words ·/)).toContainText(String(expectedWords));
  await page.getByRole("button", { name: "Analyze" }).click();

  await expect(page.getByRole("heading", { name: "Pasted text", exact: true })).toBeVisible();
  // External modules did not run: no score, explicit state.
  await expect(page.getByText("Not run (no consent)").first()).toBeVisible();
  await expect(page.getByText("No score is shown because this check did not complete.").first()).toBeVisible();
  // Local duplication completed and the repeated sentence is highlighted.
  await expect(page.getByText(/Internal duplication \(1 repeated sentence\)/)).toBeVisible();
  await expect(page.getByTestId("highlighted-text").locator("mark.hl-duplicate")).toHaveCount(1);
  await expect(page.getByText(/Incomplete analysis/)).toBeVisible();
});

test("consenting without configured providers shows 'Unavailable', never a score", async ({ page }) => {
  await page.goto("/ai-content-detector");
  await page.getByLabel("Paste your text").fill(ESSAY);
  await page.getByRole("checkbox", { name: /Send my text to external providers/ }).check();
  await page.getByRole("button", { name: "Analyze" }).click();
  await expect(page.getByText("Unavailable").first()).toBeVisible();
  await expect(page.getByText(/No validated AI detector is configured/).first()).toBeVisible();
  const aiCard = page.getByTestId("ai-card");
  await expect(aiCard).toContainText("No score is shown");
  await expect(aiCard.getByText(/patterns detected|Inconclusive/)).toHaveCount(0);
});

test("upload DOCX and PDF extracts text into the editor", async ({ page }) => {
  await page.goto("/docx-plagiarism-checker");
  await page.getByLabel("Upload document").setInputFiles(path.join(FIX, "essay.docx"));
  await expect(page.getByLabel("Paste your text")).toHaveValue(/Photosynthesis converts light energy/);
  await expect(page.getByText("Text extracted from essay.docx")).toBeVisible();

  await page.getByLabel("Upload document").setInputFiles(path.join(FIX, "essay.pdf"));
  await expect(page.getByLabel("Paste your text")).toHaveValue(/Calvin cycle/);
});

test("disguised executable is rejected", async ({ page }) => {
  await page.goto("/pdf-plagiarism-checker");
  await page.getByLabel("Upload document").setInputFiles(path.join(FIX, "fake.pdf"));
  await expect(page.getByRole("alert").filter({ hasText: "Could not read the file" })).toContainText(/Unsupported file type/);
});

test("download PDF report and delete analysis", async ({ page }) => {
  await page.goto("/duplicate-content-checker");
  await page.getByLabel("Paste your text").fill(ESSAY);
  await page.getByRole("button", { name: "Analyze" }).click();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download PDF" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/^plagix-report-[0-9a-f]{8}\.pdf$/);
  await page.getByRole("button", { name: "Delete" }).click();
  await expect(page.getByLabel("Paste your text")).toBeVisible();
});

test("reference comparison highlights shared passages", async ({ page }) => {
  await page.goto("/duplicate-content-checker");
  await page.getByLabel("Paste your text").fill(ESSAY);
  await page.getByText("Compare with your own reference texts").click();
  await page.getByRole("button", { name: "+ Add reference text" }).click();
  await page.getByLabel("Reference 1 text").fill("Industry report. Solar and wind installations became significantly cheaper because of manufacturing scale. End.");
  await page.getByRole("button", { name: "Analyze" }).click();
  await expect(page.getByText("Similarity to your reference texts")).toBeVisible();
  await expect(page.getByTestId("highlighted-text").locator("mark.hl-exact")).toHaveCount(1);
});

test("proxy does not expose webhooks or admin endpoints", async ({ request }) => {
  expect((await request.post("/api/webhooks/copyleaks/completed/sabc", { data: {} })).status()).toBe(404);
  expect((await request.get("/api/health/providers")).status()).toBe(404);
  expect((await request.get("/api/admin/usage")).status()).toBe(404);
  expect((await request.get("/api/health")).status()).toBe(200);
});

test("SEO: sitemap, robots, metadata and structured data", async ({ page, request }) => {
  const indexResponse = await request.get("/sitemap-index.xml");
  expect(indexResponse.ok()).toBe(true);
  const sitemapIndex = await indexResponse.text();
  expect(sitemapIndex).toContain("https://plagix.sortstoolstack.in/sitemap-0.xml");

  const sitemapResponse = await request.get("/sitemap-0.xml");
  expect(sitemapResponse.ok()).toBe(true);
  const sitemap = await sitemapResponse.text();
  for (const path of ["/plagiarism-checker", "/ai-content-detector", "/privacy", "/faq", "/disclaimer"]) {
    expect(sitemap).toContain(`https://plagix.sortstoolstack.in${path}</loc>`);
  }
  expect(sitemap).toMatch(/<lastmod>\d{4}-\d{2}-\d{2}<\/lastmod>/);
  expect((await request.get("/sitemap.xml")).status()).toBe(404);

  const robots = await (await request.get("/robots.txt")).text();
  expect(robots).toContain("Disallow: /api/");
  expect(robots.match(/^Sitemap: .*$/gm)).toEqual(["Sitemap: https://plagix.sortstoolstack.in/sitemap-index.xml"]);
  expect(robots).toContain("Sitemap: https://plagix.sortstoolstack.in/sitemap-index.xml");

  await page.goto("/plagiarism-checker");
  await expect(page).toHaveTitle(/Plagiarism Checker/);
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", /\/plagiarism-checker$/);
  const ld = await page.locator('script[type="application/ld+json"]').allTextContents();
  expect(ld.some((s) => s.includes("BreadcrumbList"))).toBe(true);
  const faq = ld.map((s) => JSON.parse(s)).find((schema) => schema["@type"] === "FAQPage");
  expect(faq?.mainEntity).toHaveLength(4);
});

test("trust pages have unique metadata, breadcrumbs, and contact details", async ({ page }) => {
  const routes = ["about", "contact", "privacy", "terms", "disclaimer"];
  const titles = new Set<string>();

  for (const route of routes) {
    await page.goto(`/${route}`);
    await expect(page.locator("h1")).toHaveCount(1);
    const title = await page.title();
    expect(title).toBeTruthy();
    expect(titles.has(title)).toBe(false);
    titles.add(title);
    await expect(page.locator('meta[name="description"]')).not.toHaveAttribute("content", "");
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", `https://plagix.sortstoolstack.in/${route}`);

    const schemas = (await page.locator('script[type="application/ld+json"]').allTextContents()).map((value) => JSON.parse(value));
    expect(schemas.some((schema) => schema["@type"] === "BreadcrumbList")).toBe(true);
    if (route === "about") expect(schemas.some((schema) => schema["@type"] === "AboutPage")).toBe(true);
    if (route === "contact") {
      expect(schemas.some((schema) => schema["@type"] === "ContactPage")).toBe(true);
      await expect(page.locator("main").getByRole("link", { name: "sortssupport@gmail.com" })).toHaveAttribute(
        "href",
        "mailto:sortssupport@gmail.com",
      );
    }
  }
});

test("theme toggle persists dark mode", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/dark/);
});

test("@mobile layout has no horizontal overflow and menu works", async ({ page }) => {
  await page.goto("/");
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
  await page.getByLabel("Open menu").click();
  await page.getByRole("navigation", { name: "Mobile" }).getByRole("link", { name: "AI Content Detector" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "AI Content Detector" })).toBeVisible();
  await page.getByLabel("Paste your text").fill(ESSAY);
  await page.getByRole("button", { name: "Analyze" }).click();
  await expect(page.getByText("Not run (no consent)").first()).toBeVisible();
});

test("AI-assisted panel shows 'Groq disabled' and offers no fake output", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Paste your text").fill(ESSAY);
  await page.getByRole("button", { name: "Analyze" }).click();
  const panel = page.getByTestId("assist-panel");
  await expect(panel).toContainText("Groq disabled");
  await expect(panel).toContainText("ENABLE_GROQ=false");
  await expect(panel.getByRole("button", { name: "Explain findings" })).toHaveCount(0);
  await expect(panel).toContainText("not");
});
