import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/disclaimer",
  "PLAGIX Disclaimer: Limits of Local Text Analysis",
  "Understand what local reference comparisons, citation patterns and writing signals can show, what they miss, and why they cannot prove intent or authorship.",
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
      <h2>AI authorship is not determined</h2>
      <p>
        Browser-only PLAGIX does not run an AI-authorship model or provide an AI probability. Writing-pattern signals cannot prove
        that a person or model wrote a document and must not be used as the sole basis for an accusation or penalty.
      </p>
      <h2>Coverage limits</h2>
      <p>
        Local similarity checks compare only with the reference text you provide. No web, paywalled or academic database search is
        performed in browser-only mode.
      </p>
      <h2>Third-party results</h2>
      <p>
        Optional remote API functionality is not enabled by default. A deployment that configures a remote service may have different
        data practices and limitations.
      </p>
    </InfoPage>
  );
}
