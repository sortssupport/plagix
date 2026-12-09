import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata("/contact", "Contact", "How to contact the PLAGIX Plagiarism & AI Detector team.");

export default function Page() {
  return (
    <InfoPage path="/contact" title="Contact">
      {SITE.contactEmail ? (
        <p>
          Questions, feedback or data requests: <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>.
        </p>
      ) : (
        <p>Contact details for the PLAGIX team will be published here.</p>
      )}
      <h2>Reporting a problem with a result</h2>
      <p>
        Please describe the check you ran and what you expected. For privacy reasons, don&apos;t send the full document unless we ask
        for it. We don&apos;t keep a copy of your analysis, so we can&apos;t look it up.
      </p>
    </InfoPage>
  );
}
