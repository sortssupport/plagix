import { InfoPage, infoMetadata } from "@/components/InfoPage";
import { Faq } from "@/components/seo";
import { GENERAL_FAQ, TOOL_PAGES } from "@/lib/site";

export const metadata = infoMetadata(
  "/faq",
  "PLAGIX FAQ: Local Text and Writing Checks",
  "Answers about browser-based text comparison, local writing and citation checks, supported files, private processing, and the limits of similarity signals.",
);

const ALL = [...GENERAL_FAQ, ...TOOL_PAGES.flatMap((t) => t.faq)].filter((f, i, arr) => arr.findIndex((g) => g.q === f.q) === i);

export default function Page() {
  return (
    <InfoPage path="/faq" title="Frequently asked questions">
      <p>Answers to common questions about how PLAGIX works, what its results mean and how your data is handled.</p>
      <div className="not-prose mt-8">
        <Faq items={ALL} heading="All questions" />
      </div>
    </InfoPage>
  );
}
