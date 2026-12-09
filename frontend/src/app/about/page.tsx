import Link from "next/link";

import { InfoPage, infoMetadata } from "@/components/InfoPage";

export const metadata = infoMetadata(
  "/about",
  "About PLAGIX Plagiarism & AI Detector",
  "How PLAGIX checks text for plagiarism, AI-writing patterns, duplicates and citations, and the principles behind its results.",
);

export default function Page() {
  return (
    <InfoPage path="/about" title="About PLAGIX Plagiarism & AI Detector">
      <p>
        PLAGIX Plagiarism &amp; AI Detector is part of the SORTS Tool Stack ecosystem. It helps students, educators, researchers, publishers and
        content teams review writing before it is submitted or published.
      </p>
      <h2>Our principles</h2>
      <ul>
        <li>
          <strong>Real providers, no invented numbers.</strong> Plagiarism matches come from real pages found by Tavily web search and real
          works found in OpenAlex, compared passage by passage on our servers; AI-writing estimates come from GPTZero. If a provider is unavailable or fails, we show that, never a placeholder score.
        </li>
        <li>
          <strong>Separate measures stay separate.</strong> Web similarity, similarity to your own reference texts, internal
          duplication and AI-writing likelihood measure different things, so we never add them together.
        </li>
        <li>
          <strong>Explain every score.</strong> Each result states what it measures, how it was produced and what it cannot tell you.
        </li>
        <li>
          <strong>Privacy by default.</strong> No accounts and no stored documents. Third parties receive your text only with your
          consent.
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
