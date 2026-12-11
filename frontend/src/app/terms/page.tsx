import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/terms",
  "Terms of Use | PLAGIX by SORTS ToolStack",
  "Review the PLAGIX terms for acceptable use, browser-based text analysis, supported files, optional remote APIs, limitations, and user responsibilities.",
);

export default function Page() {
  return (
    <InfoPage path="/terms" title="Terms of Use" updated={SITE.contentUpdated}>
      <p>
        These terms apply to your use of PLAGIX, a SORTS ToolStack website. By using the site, you agree to use it lawfully
        and in a way that respects the rights and privacy of others. If you do not agree, do not use the tools.
      </p>
      <h2>Permitted use and your content</h2>
      <p>
        You may use PLAGIX to review text you own or are authorized to process. You remain responsible for having the rights
        and permissions needed to use your text and any comparison references. Do not use the service to violate copyright,
        privacy, confidentiality, academic-integrity, or other applicable rules.
      </p>
      <p>
        Avoid entering sensitive personal information or confidential material. In the default browser-only setup, text is
        processed locally. A deployment with a configured remote API may transmit submissions to that service; review the
        applicable privacy information before using it.
      </p>
      <h2>Tool results and limitations</h2>
      <p>
        Similarity, duplication, readability, and citation indicators are automated signals and may be incomplete or incorrect.
        Similarity only compares the references available to the selected tool; it does not establish plagiarism. PLAGIX does
        not determine AI authorship. Confirm results independently and do not rely on them as the sole basis for academic,
        employment, legal, or disciplinary decisions.
      </p>
      <p>
        The site and tools are provided on an “as available” basis. SORTS ToolStack does not promise uninterrupted access,
        error-free operation, or that a result will meet a particular purpose. To the extent allowed by applicable law, no
        warranties are made about the completeness or accuracy of automated results.
      </p>
      <h2>Availability and updates</h2>
      <p>
        Features may change, be temporarily unavailable, or be removed. We may update these terms when the service or applicable
        requirements change. The date above indicates the current published revision.
      </p>
      <h2>Contact</h2>
      <p>
        Questions about these terms can be sent to <a href="mailto:sortssupport@gmail.com">sortssupport@gmail.com</a>.
      </p>
    </InfoPage>
  );
}
