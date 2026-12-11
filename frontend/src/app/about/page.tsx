import Link from "next/link";

import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { JsonLd } from "@/components/seo";
import { absoluteUrl } from "@/lib/site";

export const metadata = infoMetadata(
  "/about",
  "About PLAGIX | SORTS ToolStack",
  "Learn about SORTS ToolStack's mission and how PLAGIX helps students, writers, educators, and professionals review text privately in their browser.",
);

export default function Page() {
  return (
    <>
      <InfoPage path="/about" title="About PLAGIX">
        <p>
          PLAGIX is a writing-support tool from SORTS ToolStack, built around our mission: “Making Technology, Knowledge, and
          Digital Tools Easy for Everyone.” It gives students, writers, educators, researchers, and professionals a clear place
          to review text before they submit, teach from, or publish it.
        </p>
        <p>
          In the default browser-only setup, text and supported files are processed in the current page. You can compare a
          document with up to five reference texts you choose, inspect repeated passages, and review basic writing and citation
          patterns. Similarity calculations use text overlap signals such as word shingles, sentence overlap, and cosine
          similarity; they do not search the public web or academic databases.
        </p>
        <h2>How to use PLAGIX</h2>
        <ol>
          <li>Paste at least 20 words, or select a supported local text or DOCX file.</li>
          <li>Choose the checks that fit your task and optionally add up to five comparison references.</li>
          <li>Read the highlighted passages and indicators in context, then verify sources and citations yourself.</li>
        </ol>
        <p>
          The tool is designed to make review understandable, not to make decisions for you. A match can come from a quotation,
          a common phrase, or your own earlier writing. Citation-pattern checks cannot confirm that a source exists or that a
          reference follows every style rule. PLAGIX does not produce an AI-authorship probability or establish who wrote a
          document.
        </p>
        <h2>Our principles</h2>
        <ul>
          <li>
            <strong>Privacy by default.</strong> In the default local configuration, supported files and text stay in your
            browser and are not uploaded. A separately configured remote API changes how submissions are processed; review its
            terms before using it.
          </li>
          <li>
            <strong>Explain the limits.</strong> Separate measures remain separate, and each result is a prompt for human
            review rather than a verdict about intent, authorship, or misconduct.
          </li>
          <li>
            <strong>Useful across experience levels.</strong> Clear instructions and plain-language explanations help people
            understand what a check can—and cannot—show.
          </li>
        </ul>
        <p>
          Read the <Link href="/disclaimer">disclaimer</Link> for more on interpreting results, or the{" "}
          <Link href="/privacy">privacy policy</Link> for information about data handling.
        </p>
      </InfoPage>
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "AboutPage",
          name: "About PLAGIX",
          url: absoluteUrl("/about"),
          description: "About PLAGIX, a private writing review tool from SORTS ToolStack.",
        }}
      />
    </>
  );
}
