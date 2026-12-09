import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata("/terms", "Terms of Use", "Terms for using the PLAGIX Plagiarism & AI Detector.");

// NOTE: Draft. Requires legal review and operator details before launch.
export default function Page() {
  return (
    <InfoPage path="/terms" title="Terms of Use" updated={SITE.contentUpdated}>
      <h2>Using the service</h2>
      <p>
        You may use PLAGIX to analyse text you own or are authorised to submit. Do not submit content you have no right to share, or
        content containing sensitive personal data, especially if you consent to third-party processing.
      </p>
      <h2>Fair use and limits</h2>
      <p>
        To keep the service available, we apply rate limits and may block automated or abusive use. External checks depend on paid
        providers and may be limited or temporarily unavailable.
      </p>
      <h2>No warranty</h2>
      <p>
        Results are automated and may be incomplete or wrong. Similarity scores depend on what sources a provider can access. AI-writing
        estimates are probabilistic. The service is provided “as is”, without warranties of accuracy or fitness for a particular
        purpose.
      </p>
      <h2>Your responsibility</h2>
      <p>
        You are responsible for how you use results. Do not base academic, employment or disciplinary decisions on PLAGIX results
        alone.
      </p>
      <h2>Changes</h2>
      <p>We may update these terms. The date above shows the latest revision.</p>
    </InfoPage>
  );
}
