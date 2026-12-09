import type { Metadata } from "next";
import Link from "next/link";

import { AdSlot } from "@/components/AdSlot";
import { Analyzer } from "@/components/analyzer/Analyzer";
import { FeatureCard, ICONS, ToolCards } from "@/components/marketing";
import { Faq } from "@/components/seo";
import { SectionHeading } from "@/components/ui";
import { GENERAL_FAQ } from "@/lib/site";

export const metadata: Metadata = { alternates: { canonical: "/" } };

const STEPS = [
  { t: "Add your text", d: "Paste text or upload a PDF, DOCX or TXT file. Check the extracted text before you analyse it." },
  { t: "Choose checks and consent", d: "Pick the checks you need. External providers receive your text only if you tick the consent box." },
  { t: "Checks run in parallel", d: "Plagiarism, AI detection and local checks run independently. One failing does not block the others." },
  { t: "Review and download", d: "Inspect highlighted passages and sources, then download a PDF report or copy a summary." },
];

export default function Home() {
  return (
    <>
      <section className="border-b border-border bg-surface">
        <div className="mx-auto max-w-6xl px-4 pb-14 pt-12 sm:pt-16">
          <div className="mx-auto mb-10 max-w-3xl text-center">
            <h1 className="text-3xl font-extrabold tracking-tight sm:text-5xl">
              Check for plagiarism and AI writing, <span className="text-brand">with results you can trust</span>
            </h1>
            <p className="mt-4 text-base text-muted sm:text-lg">
              PLAGIX scans your text against web sources, estimates AI-writing patterns, finds duplicates and checks citations. Every
              score says what it measures, and checks that did not run are clearly marked, never filled with estimates.
            </p>
          </div>
          <div className="mx-auto max-w-4xl">
            <Analyzer defaultChecks={{ plagiarism: true, ai_detection: true, duplicate: true, grammar: false, citations: true }} />
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16">
        <SectionHeading eyebrow="Features" title="One analysis, clearly separated results" intro="Similarity and AI-writing estimates measure different things, so we never combine them into a single score." />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <FeatureCard icon={ICONS.globe} title="Web plagiarism">
            Searches the web (Tavily) and academic records (OpenAlex), then compares your text passage by passage. Every match
            shows the real source link and the matching text side by side.
          </FeatureCard>
          <FeatureCard icon={ICONS.spark} title="AI-writing estimate">
            The GPTZero class probabilities and confidence level, shown as returned, with limitations stated alongside.
          </FeatureCard>
          <FeatureCard icon={ICONS.copy} title="Duplicates and references">
            Local detection of repeated sentences, plus comparison with up to five texts you supply.
          </FeatureCard>
          <FeatureCard icon={ICONS.quote} title="Citation checks">
            Finds citations missing from your reference list, uncited references and DOIs that do not resolve in Crossref.
          </FeatureCard>
          <FeatureCard icon={ICONS.file} title="PDF, DOCX and TXT">
            Text is extracted in memory and checked by file content, not extension. Macros and scripts never run.
          </FeatureCard>
          <FeatureCard icon={ICONS.pen} title="Writing feedback">
            Readability scores, long sentences and repeated words, plus LanguageTool grammar checks when enabled.
          </FeatureCard>
          <FeatureCard icon={ICONS.report} title="Downloadable reports">
            A PDF report with sources, passages, provider status, methodology and limitations. Print or copy a summary.
          </FeatureCard>
          <FeatureCard icon={ICONS.shield} title="Privacy by default">
            No accounts, and no stored documents. Results expire within an hour, and you can delete them sooner.
          </FeatureCard>
        </div>
      </section>

      <section className="border-y border-border bg-surface">
        <div className="mx-auto max-w-6xl px-4 py-16">
          <SectionHeading eyebrow="How it works" title="From text to report in four steps" />
          <ol className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s, i) => (
              <li key={s.t}>
                <span className="mb-3 inline-flex h-8 w-8 items-center justify-center rounded-full bg-brand text-sm font-bold text-white dark:text-[#0b0e17]">
                  {i + 1}
                </span>
                <h3 className="font-semibold">{s.t}</h3>
                <p className="mt-1 text-sm text-muted">{s.d}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-8 px-4 py-16 lg:grid-cols-2">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Supported formats</h2>
          <ul className="mt-4 space-y-3 text-sm">
            <li><strong>PDF</strong> <span className="text-muted">— text-based PDFs up to 10 MB. Scanned (image-only) PDFs are detected; OCR is not available yet.</span></li>
            <li><strong>DOCX</strong> <span className="text-muted">— Word documents. Body text is extracted; macros are ignored and never executed.</span></li>
            <li><strong>TXT</strong> <span className="text-muted">— UTF-8, UTF-16 or Windows-1252 plain text.</span></li>
            <li><strong>Pasted text</strong> <span className="text-muted">— 20 words to 150,000 characters.</span></li>
          </ul>
        </div>
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Your privacy</h2>
          <p className="mt-4 text-sm leading-relaxed text-muted">
            Uploaded files are processed in memory and never saved. Extracted text and results are held in server memory for up
            to one hour so you can view your report, and are never written to logs. Sentence samples go to Tavily and OpenAlex, and your text to
            GPTZero or LanguageTool, only when you consent for that analysis. Those providers process it under their own terms.{" "}
            <Link href="/privacy" className="text-brand underline">
              Read the privacy policy
            </Link>
            .
          </p>
        </div>
      </section>

      <AdSlot slot="home-mid" className="mx-auto max-w-4xl px-4" />

      <section className="mx-auto max-w-6xl px-4 py-12">
        <SectionHeading title="Specialised checkers" />
        <ToolCards />
      </section>

      <section className="px-4 py-12">
        <Faq items={GENERAL_FAQ} />
      </section>
    </>
  );
}
