import type { ProviderStatus } from "@/lib/types";

import { StatusBadge } from "../ui";

const MODULE_LABEL: Record<string, string> = {
  plagiarism: "External plagiarism",
  ai_detection: "AI detection",
  duplication: "Internal duplication",
  local_similarity: "Reference comparison",
  grammar: "Grammar & writing",
  citations: "Citations",
};

export function moduleLabel(m: string) {
  return MODULE_LABEL[m] ?? m;
}

export function AnalysisProgress({ statuses, passagesPending }: { statuses: ProviderStatus[]; passagesPending?: boolean }) {
  const done = statuses.filter((s) => s.state !== "pending").length;
  const pct = statuses.length ? Math.round((done / statuses.length) * 100) : 0;
  return (
    <div aria-live="polite">
      <div className="mb-3 flex items-center justify-between text-sm">
        <span className="font-semibold">
          {done} of {statuses.length} checks finished
        </span>
        <span className="text-muted">{pct}%</span>
      </div>
      <div className="mb-4 h-2 overflow-hidden rounded-full bg-surface-2" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Analysis progress">
        <div className="h-full bg-brand transition-all duration-500" style={{ width: `${pct}%` }} />
      </div>
      <ul className="space-y-2">
        {statuses.map((s) => (
          <li key={s.module} className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <span>
              {moduleLabel(s.module)} <span className="text-xs text-muted">· {s.provider}</span>
            </span>
            <StatusBadge state={s.state} />
            {s.message && s.state !== "completed" && <p className="w-full text-xs text-muted">{s.message}</p>}
          </li>
        ))}
        {passagesPending && <li className="text-xs text-muted">Retrieving matched passages from the plagiarism provider…</li>}
      </ul>
    </div>
  );
}
