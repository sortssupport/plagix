import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/contact",
  "Contact the PLAGIX Team About Private Text Checks",
  "Find contact information for questions about PLAGIX, feedback about browser-based text analysis, or queries about an optional remote API now.",
);

export default function Page() {
  return (
    <InfoPage path="/contact" title="Contact">
      {SITE.contactEmail ? (
        <p>
          Questions, feedback or data requests: <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>.
        </p>
      ) : (
        <p>Contact details are not configured for this deployment. Check back later for a verified PLAGIX support address.</p>
      )}
      <h2>Reporting a problem with a result</h2>
      <p>
        Please describe the check you ran and what you expected. For privacy reasons, don&apos;t send the full document unless we ask
        for it. We don&apos;t keep a copy of your analysis, so we can&apos;t look it up.
      </p>
    </InfoPage>
  );
}
