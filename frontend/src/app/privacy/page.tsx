import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/privacy",
  "PLAGIX Privacy Policy: Browser-Based Text Analysis",
  "Learn how PLAGIX processes text and supported files locally in your browser, what an optional remote API means, and how to contact the site operator.",
);

// Have the policy reviewed by qualified counsel and add operator identity details before launch.
export default function Page() {
  return (
    <InfoPage path="/privacy" title="Privacy Policy" updated={SITE.contentUpdated}>
      <h2>Summary</h2>
      <ul>
        <li>Local browser mode does not upload documents or text to PLAGIX.</li>
        <li>Analysis and supported file extraction happen in the current browser page.</li>
        <li>A separately configured remote API is optional and may have different data practices.</li>
      </ul>

      <h2>What we process</h2>
      <p>
        <strong>Text and files you submit.</strong> In the default browser-only mode, supported files are read and text is analysed in
        your browser. PLAGIX does not upload or persist this content. Reset or close the page to clear the current analysis from the
        application state; browser and operating-system memory handling is outside our control.
      </p>
      <p>
        <strong>Technical data.</strong> The website host may process routine connection data such as IP addresses and request
        metadata according to its own terms. The local analyzer does not send document text to the website host.
      </p>

      <h2>Optional remote services</h2>
      <ul>
        <li>No external analysis service is contacted in the default browser-only mode.</li>
        <li>If a site operator builds a version with <code>NEXT_PUBLIC_API_BASE_URL</code>, submissions go to that configured API. Review the operator&apos;s privacy policy before using it.</li>
        <li>Any third-party processing performed by a configured API is governed by that API operator and its providers; this static site does not independently control those services.</li>
      </ul>
      <p>
        The application does not include remote AI detection, internet-wide plagiarism search, Crossref resolution or third-party
        grammar APIs in local mode.
      </p>

      <h2>Cookies and storage</h2>
      <p>
        We store your light or dark theme choice in your browser&apos;s local storage. We do not set tracking cookies by default.
        Advertising is disabled unless an operator configures a publisher ID; any applicable consent requirements remain the operator&apos;s responsibility.
      </p>

      <h2>Your rights</h2>
      <p>
        PLAGIX does not receive document text in local mode. For questions about the site or an optional remote API, see the contact page.
      </p>
    </InfoPage>
  );
}
