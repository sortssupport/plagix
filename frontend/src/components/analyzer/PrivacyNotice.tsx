import Link from "next/link";

import type { Checks } from "@/lib/types";

/** Explicit, per-analysis consent for third-party processing. */
export function PrivacyNotice({
  checks,
  consent,
  onConsent,
}: {
  checks: Checks;
  consent: boolean;
  onConsent: (v: boolean) => void;
}) {
  const providers: string[] = [];
  if (checks.plagiarism)
    providers.push(
      "Tavily (web search) and OpenAlex (academic search): a few sentences sampled from your text, not the whole document; or Copyleaks (full-text scan) if the operator has enabled it",
    );
  if (checks.ai_detection) providers.push("GPTZero (AI-writing detection)");
  if (checks.grammar) providers.push("LanguageTool (spelling and grammar, if configured)");
  if (checks.citations) providers.push("Crossref (DOI lookup — only DOIs are sent, not your text)");
  if (providers.length === 0) {
    return (
      <p className="text-xs text-muted">
        The selected checks run entirely on PLAGIX servers. Your text is not sent to third parties.
      </p>
    );
  }
  return (
    <div className="rounded-lg border border-border bg-surface-2 p-3.5 text-sm">
      <label className="flex cursor-pointer items-start gap-3">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => onConsent(e.target.checked)}
          className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--brand)]"
        />
        <span>
          <span className="font-semibold">Send my text to external providers for this analysis.</span>{" "}
          <span className="text-muted">
            These services will receive it: {providers.join("; ")}. They process data under their own terms. Without consent,
            only local checks run and the external results are shown as “not run”.{" "}
            <Link href="/privacy" className="text-brand underline">
              Privacy policy
            </Link>
          </span>
        </span>
      </label>
    </div>
  );
}
