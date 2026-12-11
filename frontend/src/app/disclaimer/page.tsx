import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/disclaimer",
  "Disclaimer | PLAGIX by SORTS ToolStack",
  "Understand the limits of PLAGIX similarity, writing, citation, and file checks. Results are informational signals, not proof of plagiarism, authorship, or source accuracy.",
);

export default function Page() {
  return (
    <InfoPage path="/disclaimer" title="Disclaimer" updated={SITE.contentUpdated}>
      <p>
        PLAGIX is provided by SORTS ToolStack for general writing review and educational use. It is not a substitute for
        professional advice, a human review, or the rules and guidance of your school, publisher, employer, or institution.
      </p>
      <h2>Similarity is not plagiarism</h2>
      <p>
        A similarity score shows how much text matches other sources. Quotations, citations, common phrases, templates and an
        author&apos;s own earlier work can all match legitimately. Browser-only comparisons are limited to references you provide;
        they do not search the internet, subscription services, or academic databases. Deciding whether plagiarism occurred
        requires human judgment and the full context.
      </p>
      <h2>Writing signals do not determine authorship</h2>
      <p>
        Browser-only PLAGIX does not run an AI-authorship model or provide an AI probability. Readability and writing-pattern
        signals are heuristic, can be affected by language and writing style, and cannot prove that a person or model wrote a
        document. They must not be used as the sole basis for an accusation or penalty.
      </p>
      <p>
        Citation checks recognize patterns but do not confirm a source exists, resolve a DOI, or guarantee that a citation
        follows a style guide. File extraction may omit document elements or preserve text in an unexpected order; review
        extracted text before relying on an analysis.
      </p>
      <h2>Privacy and third-party services</h2>
      <p>
        The default browser-only setup processes text in your browser. A deployment that configures a remote analysis API may
        send submissions to that service and have different data practices. Review the relevant privacy terms before use.
        PLAGIX results are informational only, and you are responsible for verifying them in context.
      </p>
      <p>
        No result guarantees that a document is original, that every overlap has been found, or that a citation is complete.
        A low score does not rule out unattributed material, and a high score does not establish intent. Decisions should take
        account of source material, assignment or publication rules, and a qualified person&apos;s review.
      </p>
      <p>
        To the extent allowed by applicable law, SORTS ToolStack is not responsible for decisions made solely from an
        automated indicator. Use the tools as a preliminary aid, confirm important findings independently, and contact the
        relevant institution or professional when a formal determination is needed.
      </p>
      <p>
        For questions about these limitations, contact SORTS ToolStack at{" "}
        <a href="mailto:sortssupport@gmail.com">sortssupport@gmail.com</a>.
      </p>
    </InfoPage>
  );
}
