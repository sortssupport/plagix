import { similarityTone } from "@/lib/summary";

import { cx } from "../ui";

const TONE_STROKE = { ok: "var(--ok)", warn: "var(--warn)", danger: "var(--danger)" };

/** Ring gauge for a percentage the backend computed. Renders nothing for null. */
export function SimilarityIndicator({ value, label, size = 112 }: { value: number; label: string; size?: number }) {
  const tone = similarityTone(value);
  const r = 44;
  const c = 2 * Math.PI * r;
  const dash = (Math.min(100, Math.max(0, value)) / 100) * c;
  return (
    <figure className="flex flex-col items-center gap-2">
      <svg width={size} height={size} viewBox="0 0 100 100" role="img" aria-label={`${label}: ${value.toFixed(1)} percent`}>
        <circle cx="50" cy="50" r={r} fill="none" stroke="var(--surface-2)" strokeWidth="9" />
        <circle
          cx="50"
          cy="50"
          r={r}
          fill="none"
          stroke={TONE_STROKE[tone]}
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${c}`}
          transform="rotate(-90 50 50)"
        />
        <text x="50" y="55" textAnchor="middle" fontSize="19" fontWeight="700" fill="var(--text)">
          {value.toFixed(1)}%
        </text>
      </svg>
      <figcaption className="text-center text-xs font-medium text-muted">{label}</figcaption>
    </figure>
  );
}

const CLASS_COLORS: Record<string, string> = { human: "var(--ok)", mixed: "var(--warn)", ai: "var(--brand)" };
const CLASS_LABEL: Record<string, string> = { human: "Human", mixed: "Mixed", ai: "AI" };

/** Stacked bar of provider class probabilities — values shown exactly as returned. */
export function AIProbabilityIndicator({ probabilities }: { probabilities: Record<string, number> }) {
  const entries = ["human", "mixed", "ai"].filter((k) => k in probabilities).map((k) => [k, probabilities[k]] as const);
  return (
    <div>
      <div className="flex h-3 overflow-hidden rounded-full bg-surface-2" role="img" aria-label={entries.map(([k, v]) => `${CLASS_LABEL[k]} ${(v * 100).toFixed(1)}%`).join(", ")}>
        {entries.map(([k, v]) => (
          <div key={k} style={{ width: `${v * 100}%`, background: CLASS_COLORS[k] }} />
        ))}
      </div>
      <dl className="mt-3 grid grid-cols-3 gap-2 text-center text-sm">
        {entries.map(([k, v]) => (
          <div key={k}>
            <dt className="flex items-center justify-center gap-1.5 text-xs text-muted">
              <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: CLASS_COLORS[k] }} aria-hidden="true" />
              {CLASS_LABEL[k]}
            </dt>
            <dd className="font-semibold">{(v * 100).toFixed(1)}%</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function Stat({ label, value, className }: { label: string; value: string | number; className?: string }) {
  return (
    <div className={cx("rounded-lg bg-surface-2 p-3", className)}>
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="mt-0.5 text-lg font-semibold">{value}</dd>
    </div>
  );
}
