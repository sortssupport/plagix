import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { SITE } from "@/lib/site";

export const metadata = infoMetadata(
  "/terms",
  "PLAGIX Terms for Browser-Based Text Analysis",
  "Read the terms for using PLAGIX local text comparison, supported file extraction, heuristic writing checks, and optional remote API features.",
);

// NOTE: Draft. Requires legal review and operator details before launch.
export default function Page() {
  return (
    <InfoPage path="/terms" title="Terms of Use" updated={SITE.contentUpdated}>
      <h2>Using the service</h2>
      <p>
        You may use PLAGIX to analyse text you own or are authorised to submit. Do not submit content you have no right to share, or
        content containing sensitive personal data, especially if you use a build with an optional remote API.
      </p>
      <h2>Fair use and limits</h2>
      <p>
        Local analysis runs in your browser. Optional remote API functionality depends on services configured by the site operator
        and may be unavailable.
      </p>
      <h2>No warranty</h2>
      <p>
        Results use heuristic text comparisons and writing signals and may be incomplete or wrong. Similarity only covers text you
        provide; no AI-authorship verdict is made. The service is provided “as is”, without warranties of accuracy or fitness for a particular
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
