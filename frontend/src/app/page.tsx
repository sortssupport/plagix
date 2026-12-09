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
  { t: "Add your text", d: "Paste text or read a TXT, Markdown, CSV, JSON, HTML or DOCX file locally in your browser." },
  { t: "Choose checks", d: "Select local reference comparison, writing quality, citation patterns and duplicate checks." },
  { t: "Checks run privately", d: "Your browser compares passages, measures writing signals and assembles the report without an API." },
  { t: "Review your report", d: "Inspect highlighted passages, limitations and indicators, then print or copy a summary." },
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
              PLAGIX compares your text with references you provide, finds duplicates and checks writing and citation patterns locally.
              No web search or AI-authorship verdict is presented.
            </p>
          </div>
          <div className="mx-auto max-w-4xl">
            <Analyzer defaultChecks={{ plagiarism: true, ai_detection: true, duplicate: true, grammar: false, citations: true }} />
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16">
        <SectionHeading eyebrow="Features" title="Private checks, clearly explained" intro="Each local check describes what it measures and what it cannot establish. No external sources or AI authorship verdicts are implied." />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <FeatureCard icon={ICONS.globe} title="Reference comparison">
            Compare your document with up to five texts you supply. Similarity and highlighted passages are limited to those references.
          </FeatureCard>
          <FeatureCard icon={ICONS.spark} title="AI detection limits">
            No AI authorship model or probability is provided. Writing patterns cannot prove who wrote a document.
          </FeatureCard>
          <FeatureCard icon={ICONS.copy} title="Duplicates and references">
            Local detection of repeated sentences, plus comparison with up to five texts you supply.
          </FeatureCard>
          <FeatureCard icon={ICONS.quote} title="Citation checks">
            Flags possible citation gaps and DOI strings locally; it does not resolve or verify sources.
          </FeatureCard>
          <FeatureCard icon={ICONS.file} title="Private file reading">
            Read TXT, MD, CSV, JSON, HTML and DOCX in your browser. Macros and scripts never run.
          </FeatureCard>
          <FeatureCard icon={ICONS.pen} title="Writing feedback">
            Approximate readability, long sentences, repeated words, possible passive voice and quotation checks.
          </FeatureCard>
          <FeatureCard icon={ICONS.report} title="Downloadable reports">
            Print a report or copy its summary. The report explains method and limitations without claiming online coverage.
          </FeatureCard>
          <FeatureCard icon={ICONS.shield} title="Privacy by default">
            Text is not uploaded in local mode. Reset or leave the page to clear the current analysis from application state.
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
            <li><strong>PDF</strong> <span className="text-muted">— copy selectable text from your local PDF viewer; PDF parsing and OCR are not included.</span></li>
            <li><strong>HTML</strong> <span className="text-muted">— page text is extracted locally; scripts and styles are ignored.</span></li>
            <li><strong>Markdown / CSV / JSON</strong> <span className="text-muted">— parsed as text in your browser.</span></li>
            <li><strong>DOCX</strong> <span className="text-muted">— Word documents. Body text is extracted; macros are ignored and never executed.</span></li>
            <li><strong>TXT</strong> <span className="text-muted">— plain text, parsed in the browser.</span></li>
            <li><strong>Pasted text</strong> <span className="text-muted">— 20 words to 150,000 characters.</span></li>
          </ul>
        </div>
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Your privacy</h2>
          <p className="mt-4 text-sm leading-relaxed text-muted">
            Text and supported files are processed in this browser and are not uploaded in local mode. Optional remote API
            deployments may handle data differently; review their privacy terms before enabling them.{" "}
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

      <section className="mx-auto max-w-6xl px-4 py-12">
        <h2 className="text-xl font-bold">More Free Tools from SortsToolStack</h2>
        <p className="mt-2 text-sm text-muted">Explore more tools across the SortsToolStack ecosystem.</p>
        <div className="mt-4 flex flex-wrap gap-3 text-sm">
          {[
            ["SortsToolStack Hub", "https://sortstoolstack.in"],
            ["DevTools", "https://devtools.sortstoolstack.in"],
            ["IMVORA", "https://imvora.sortstoolstack.in"],
            ["PulseGrid", "https://pulsegrid.sortstoolstack.in"],
            ["PageOx", "https://pageox.sortstoolstack.in"],
            ["Numix", "https://numix.sortstoolstack.in"],
          ].map(([label, href]) => (
            <a key={href} href={href} target="_blank" rel="noopener" className="text-brand underline break-words">
              {label}
            </a>
          ))}
        </div>
      </section>

      <section className="px-4 py-12">
        <Faq items={GENERAL_FAQ} />
      </section>
    </>
  );
}
