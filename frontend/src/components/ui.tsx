import type { ButtonHTMLAttributes, ReactNode } from "react";

import type { State } from "@/lib/types";
import { STATE_LABEL } from "@/lib/summary";

export function cx(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

type Variant = "primary" | "secondary" | "ghost" | "danger";

export function Button({
  variant = "primary",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  const styles: Record<Variant, string> = {
    primary: "bg-brand text-white hover:bg-brand-strong dark:text-[#0b0e17] disabled:opacity-50",
    secondary: "border border-border bg-surface text-text hover:bg-surface-2 disabled:opacity-50",
    ghost: "text-text hover:bg-surface-2 disabled:opacity-50",
    danger: "border border-border bg-surface text-danger hover:bg-surface-2 disabled:opacity-50",
  };
  return (
    <button
      className={cx(
        "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed",
        styles[variant],
        className,
      )}
      {...props}
    />
  );
}

export function Card({ className, children, ...rest }: { className?: string; children: ReactNode } & React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cx("rounded-xl border border-border bg-surface p-5 shadow-sm", className)} {...rest}>
      {children}
    </div>
  );
}

export function Badge({ tone = "neutral", children }: { tone?: "neutral" | "ok" | "warn" | "danger" | "brand"; children: ReactNode }) {
  const tones = {
    neutral: "bg-surface-2 text-muted",
    ok: "bg-surface-2 text-ok",
    warn: "bg-surface-2 text-warn",
    danger: "bg-surface-2 text-danger",
    brand: "bg-brand-soft text-brand",
  };
  return <span className={cx("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold", tones[tone])}>{children}</span>;
}

export function StatusBadge({ state }: { state: State }) {
  const tone =
    state === "completed" ? "ok" : state === "pending" ? "brand" : state === "failed" || state === "timeout" ? "danger" : "warn";
  return (
    <Badge tone={tone}>
      {state === "pending" && <Spinner className="mr-1.5 h-3 w-3" />}
      {STATE_LABEL[state]}
    </Badge>
  );
}

export function Spinner({ className }: { className?: string }) {
  return (
    <svg className={cx("animate-spin", className ?? "h-4 w-4")} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeOpacity="0.25" strokeWidth="4" />
      <path d="M22 12a10 10 0 0 0-10-10" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
    </svg>
  );
}

export function Alert({
  tone = "warn",
  title,
  children,
}: {
  tone?: "warn" | "danger" | "info";
  title?: string;
  children: ReactNode;
}) {
  const border = tone === "danger" ? "border-danger" : tone === "warn" ? "border-warn" : "border-brand";
  return (
    <div role={tone === "danger" ? "alert" : "status"} className={cx("rounded-lg border-l-4 bg-surface-2 p-4 text-sm", border)}>
      {title && <p className="mb-1 font-semibold">{title}</p>}
      <div className="text-muted">{children}</div>
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cx("animate-pulse rounded-md bg-surface-2", className)} aria-hidden="true" />;
}

export function SectionHeading({ eyebrow, title, intro }: { eyebrow?: string; title: string; intro?: string }) {
  return (
    <div className="mx-auto mb-10 max-w-2xl text-center">
      {eyebrow && <p className="mb-2 text-sm font-semibold uppercase tracking-wider text-brand">{eyebrow}</p>}
      <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">{title}</h2>
      {intro && <p className="mt-3 text-muted">{intro}</p>}
    </div>
  );
}
