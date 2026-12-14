import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { JsonLd } from "@/components/seo";
import { absoluteUrl } from "@/lib/site";

export const metadata = infoMetadata(
  "/contact",
  "Contact PLAGIX | SORTS ToolStack Support",
  "Contact SORTS ToolStack about PLAGIX, report a tool issue, or ask a question. Includes a troubleshooting checklist and guidance for protecting sensitive information.",
);

export default function Page() {
  return (
    <>
      <InfoPage path="/contact" title="Contact PLAGIX">
        <p>
          PLAGIX is a SORTS ToolStack project. For questions, accessibility feedback, privacy requests, or help with a tool,
          email us at{" "}
          <a className="font-semibold underline" href="mailto:sortssupport@gmail.com">
            sortssupport@gmail.com
          </a>
          .
        </p>
        <p>
          We aim to reply within two business days. Some requests need more investigation, so this is an estimate rather than a
          guaranteed response time.
        </p>
        <h2>Report a tool issue</h2>
        <p>To help us reproduce a problem, include the following details when they are relevant:</p>
        <ul>
          <li>The tool or checker you used and the checks you selected.</li>
          <li>A short description of the sample text or input context. A brief, non-sensitive example is best.</li>
          <li>What you expected to happen and what actually happened, including any visible error message.</li>
          <li>Your browser name and version, device type, and operating system.</li>
          <li>The approximate time of the issue and the steps that led to it.</li>
        </ul>
        <p>
          PLAGIX does not keep a copy of browser-only analyses, so we cannot retrieve a past report from your email address.
          Please do not send passwords, private keys, unpublished proprietary manuscripts, personal IDs, or other confidential
          information. Remove names and identifying details from examples before emailing.
        </p>
        <h2>What to include—and what not to send</h2>
        <p>
          Let us know whether the issue happened in the default browser-only setup or on a deployment connected to a remote
          analysis service. A description of the steps and a short, sanitized example usually helps more than an entire
          document. We may ask a follow-up question if the browser, selected checks, or expected result is unclear.
        </p>
        <p>
          Email is not an encrypted document-submission channel. Keep examples limited to text you are authorized to share,
          and remove names, account details, and other identifying information. If your message is about a privacy request,
          describe the request without attaching sensitive identity documents unless we specifically explain a lawful need
          and a secure method.
        </p>
        <p>
          If you use a deployment that explicitly connects to a remote analysis API, review that service&apos;s privacy
          information before sending text. For general details, see our <a href="/privacy/">privacy policy</a>.
        </p>
      </InfoPage>
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "ContactPage",
          name: "Contact PLAGIX",
          url: absoluteUrl("/contact"),
          description: "Contact SORTS ToolStack support about PLAGIX.",
          mainEntity: { "@type": "Organization", name: "SORTS ToolStack", email: "sortssupport@gmail.com" },
        }}
      />
    </>
  );
}
