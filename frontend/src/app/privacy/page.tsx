import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/privacy",
  "Privacy Policy | PLAGIX by SORTS ToolStack",
  "Read the PLAGIX privacy policy: browser-only text and file processing, optional remote API behavior, local storage, hosting data, advertising, and contact details.",
);

export default function Page() {
  return (
    <InfoPage path="/privacy" title="Privacy Policy" updated={SITE.contentUpdated}>
      <p>
        This policy describes the PLAGIX website operated as part of SORTS ToolStack. It applies to visitors using the static
        site and its browser-based tools. Questions about this policy can be sent to{" "}
        <a href="mailto:sortssupport@gmail.com">sortssupport@gmail.com</a>.
      </p>
      <h2>Text and files you choose to analyze</h2>
      <p>
        In the default browser-only configuration, supported files are read and text is analyzed in your browser. PLAGIX does
        not upload or persist that content. Reset the tool or leave the page to clear the current analysis from application
        state; browser and operating-system memory management are outside our control.
      </p>
      <p>
        A deployment can be built with a separately configured remote analysis API. In that case, the tool sends the relevant
        submission to that API and its operator may process or retain it under separate terms. Check that deployment&apos;s
        privacy information before using it; do not assume browser-only handling when a remote service is enabled.
      </p>
      <h2>Website and device information</h2>
      <p>
        The hosting provider necessarily receives connection requests and may process technical information such as IP
        addresses, request headers, and timestamps under its own privacy and retention practices. The browser-only analyzer
        does not send document text to the website host.
      </p>
      <ul>
        <li>The site stores your light or dark theme preference in your browser&apos;s local storage.</li>
        <li>PLAGIX does not use advertising or analytics cookies by default.</li>
        <li>Advertising may be enabled in a deployment by its operator. If Google AdSense is enabled, Google and its partners may use cookies or similar technologies for ad delivery and measurement, subject to applicable consent requirements and Google&apos;s policies.</li>
      </ul>
      <h2>Messages you send us</h2>
      <p>
        If you email SORTS ToolStack, we receive the message and any details you choose to include so we can respond and handle
        your request. Please do not email passwords, private keys, unpublished proprietary manuscripts, personal IDs, or
        unnecessary personal information.
      </p>
      <p>
        You can contact us at <a href="mailto:sortssupport@gmail.com">sortssupport@gmail.com</a> with privacy questions or
        requests. We will assess and respond to requests as required by applicable law. Hosting and any configured third-party
        service may have their own records and procedures.
      </p>
      <h2>Changes to this policy</h2>
      <p>We may revise this page as the site changes. The date shown above indicates the current published revision.</p>
    </InfoPage>
  );
}
