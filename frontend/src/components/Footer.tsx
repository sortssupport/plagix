import Link from "next/link";

import { INFO_PAGES, TOOL_PAGES } from "@/lib/site";

import { Logo } from "./Header";

export function Footer() {
  return (
    <footer className="mt-20 border-t border-border bg-surface">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-12 sm:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2">
          <Logo />
          <p className="mt-3 max-w-sm text-sm text-muted">
            Plagiarism, AI-writing and document checks with transparent methods. Automated results support human review. They are
            not a verdict.
          </p>
        </div>
        <nav aria-label="Tools">
          <h2 className="mb-3 text-sm font-semibold">Tools</h2>
          <ul className="space-y-2 text-sm text-muted">
            {TOOL_PAGES.map((t) => (
              <li key={t.slug}>
                <Link href={`/${t.slug}`} className="hover:text-text">
                  {t.navLabel}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <nav aria-label="Company and legal">
          <h2 className="mb-3 text-sm font-semibold">PLAGIX</h2>
          <ul className="space-y-2 text-sm text-muted">
            {INFO_PAGES.map((p) => (
              <li key={p.path}>
                <Link href={p.path} className="hover:text-text">
                  {p.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>
      <div className="border-t border-border py-5 text-center text-xs text-muted">
        PLAGIX Plagiarism &amp; AI Detector. Similarity is not proof of plagiarism; AI detection is not proof of authorship.
      </div>
    </footer>
  );
}
