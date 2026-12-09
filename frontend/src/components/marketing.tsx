import Link from "next/link";
import type { ReactNode } from "react";

import { TOOL_PAGES } from "@/lib/site";

import { Card } from "./ui";

export function FeatureCard({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <Card className="h-full">
      <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-lg bg-brand-soft text-brand" aria-hidden="true">
        {icon}
      </div>
      <h3 className="mb-1.5 font-semibold">{title}</h3>
      <p className="text-sm leading-relaxed text-muted">{children}</p>
    </Card>
  );
}

export function ToolCards({ exclude }: { exclude?: string }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {TOOL_PAGES.filter((t) => t.slug !== exclude).map((t) => (
        <Link
          key={t.slug}
          href={`/${t.slug}`}
          className="group rounded-xl border border-border bg-surface p-4 transition-colors hover:border-brand"
        >
          <p className="font-semibold group-hover:text-brand">{t.h1} →</p>
          <p className="mt-1 line-clamp-2 text-sm text-muted">{t.description}</p>
        </Link>
      ))}
    </div>
  );
}

const ic = (d: string) => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d={d} />
  </svg>
);

export const ICONS = {
  globe: ic("M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"),
  spark: ic("M12 3l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"),
  copy: ic("M8 8h12v12H8zM4 16V4h12"),
  file: ic("M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6"),
  quote: ic("M7 7h4v4H7zM7 11c0 3-1 5-3 6M15 7h4v4h-4zM15 11c0 3-1 5-3 6"),
  pen: ic("M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"),
  shield: ic("M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"),
  report: ic("M9 17v-6M13 17V7M17 17v-3M5 21h14"),
};
