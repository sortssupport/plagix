import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/disclaimer",
  "Disclaimer — Limits of Plagiarism and AI Detection",
  "What PLAGIX results can and cannot tell you about plagiarism and AI-generated writing.",
);

export default function Page() {
  return (
    <InfoPage path="/disclaimer" title="Disclaimer" updated={SITE.contentUpdated}>
      <h2>Similarity is not plagiarism</h2>
      <p>
        A similarity score shows how much text matches other sources. Quotations, citations, common phrases, templates and an
        author&apos;s own earlier work can all match legitimately. Deciding whether plagiarism occurred requires human judgement and
        the full context.
      </p>
      <h2>AI detection is an estimate</h2>
      <p>
        AI-writing detection is probabilistic and can be wrong in both directions. Short texts, non-native writing, formulaic genres
        and edited AI text all affect reliability. An AI-likelihood result is not proof that AI was used, and must not be the sole
        basis for an accusation or penalty.
      </p>
      <h2>Coverage limits</h2>
      <p>
        Providers can only match content they can access. Paywalled, private or recently published material may be missed. Academic
        database coverage depends on the provider subscription and is labelled in each report.
      </p>
      <h2>Third-party results</h2>
      <p>
        Plagiarism and AI-detection results are produced by third-party providers and shown as returned. PLAGIX does not modify
        provider scores.
      </p>
    </InfoPage>
  );
}
