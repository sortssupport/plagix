import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/privacy",
  "Privacy Policy",
  "What PLAGIX does with the text and files you check, which third-party providers process them and for how long data is kept.",
);

// NOTE: Draft prepared from the application's actual data flows. Have it reviewed by qualified
// counsel (e.g. for GDPR/UK GDPR, FERPA, COPPA as applicable) and add operator identity details before launch.
export default function Page() {
  return (
    <InfoPage path="/privacy" title="Privacy Policy" updated={SITE.contentUpdated}>
      <h2>Summary</h2>
      <ul>
        <li>We do not require an account and do not permanently store your documents or text.</li>
        <li>Your text is sent to third-party providers only when you consent for that analysis.</li>
        <li>Analysis results and the analysed text are held in server memory for up to one hour, and you can delete them sooner.</li>
      </ul>

      <h2>What we process</h2>
      <p>
        <strong>Text and files you submit.</strong> Uploaded files are read in memory to extract text and are not saved to disk or
        storage. The extracted or pasted text and the analysis results are kept in server memory for up to one hour so you can view
        and download your report. They are then discarded. You can delete them at any time with the “Delete” button.
      </p>
      <p>
        <strong>Technical data.</strong> Your IP address is used briefly in memory for rate limiting and abuse prevention. Server logs
        record request paths, status codes and timings. They never record document text.
      </p>

      <h2>Third-party processing (only with your consent)</h2>
      <ul>
        <li><strong>Tavily</strong>: web search. Receives a few sentences sampled from your text (up to 32 words each), not the whole document. Returned pages are compared with your text on our servers.</li>
        <li><strong>OpenAlex</strong>: academic search. Receives the same kind of sentence samples; only titles and abstracts of works are compared.</li>
        <li><strong>Copyleaks</strong> (only if enabled by the operator): full-text web plagiarism scanning. We request the shortest result retention the API allows (one hour after the scan completes) and ask that the document is not added to the Copyleaks shared database.</li>
        <li><strong>GPTZero</strong>: AI-writing detection.</li>
        <li><strong>LanguageTool</strong>: spelling and grammar checks, when enabled.</li>
        <li><strong>Groq</strong>: optional AI-assisted explanations of completed results, only when you tick the separate Groq consent box. Groq receives result values and short flagged excerpts, never the whole document. According to Groq&apos;s data documentation, inference data is not retained by default but may be logged for up to 30 days for reliability or abuse investigation, and is stored in the United States. Groq is not used to detect AI authorship.</li>
        <li><strong>Crossref</strong>: DOI lookups. Only DOI identifiers are sent, not your text.</li>
        <li><strong>Cloudflare Turnstile</strong>: bot protection, when enabled.</li>
      </ul>
      <p>
        Each provider processes data under its own terms and privacy policy. We do not promise any retention behaviour beyond what a
        provider&apos;s terms state. If you do not consent, only checks that run on PLAGIX servers are performed.
      </p>

      <h2>Cookies and storage</h2>
      <p>
        We store your light or dark theme choice in your browser&apos;s local storage. We do not set tracking cookies. If advertising is
        enabled in the future, this policy will be updated and consent requested where required.
      </p>

      <h2>Your rights</h2>
      <p>
        Because we do not keep your documents or create accounts, there is usually no stored personal data to access or erase. For
        questions, see the contact page.
      </p>
    </InfoPage>
  );
}
