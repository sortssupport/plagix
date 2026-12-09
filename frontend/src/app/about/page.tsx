import Link from "next/link";

import { InfoPage, infoMetadata } from "@/components/InfoPage";

export const metadata = infoMetadata(
  "/about",
  "About PLAGIX: Private Writing Check Methods",
  "Learn how PLAGIX compares only supplied references, checks writing and citation patterns in your browser, and explains the limits of local analysis.",
);

export default function Page() {
  return (
    <InfoPage path="/about" title="About PLAGIX Plagiarism & AI Detector">
      <p>
        PLAGIX is part of the SORTS Tool Stack ecosystem. It helps students, educators, researchers, publishers and content teams
        review writing before it is submitted or published using browser-based comparison and writing checks.
      </p>
      <h2>Our principles</h2>
      <ul>
        <li>
          <strong>Local analysis, no invented verdicts.</strong> Comparison is limited to the text and references you provide. PLAGIX
          does not claim internet-wide plagiarism coverage or produce an AI-authorship probability in browser-only mode.
        </li>
        <li>
          <strong>Separate measures stay separate.</strong> Reference similarity, internal duplication, readability and citation patterns
          are different signals and are not combined into a single score.
        </li>
        <li>
          <strong>Explain every score.</strong> Each result states what it measures, how it was produced and what it cannot tell you.
        </li>
        <li>
          <strong>Privacy by default.</strong> Supported files and text are analyzed in your browser and are not uploaded in local mode.
          An optional remote API is only available when explicitly configured.
        </li>
      </ul>
      <h2>What automated checks cannot do</h2>
      <p>
        Software can find matching text and estimate writing patterns. It cannot judge intent, decide whether a quotation is properly
        attributed, or prove who wrote something. Results are a starting point for a human review. See the{" "}
        <Link href="/disclaimer">disclaimer</Link>.
      </p>
    </InfoPage>
  );
}
