import Link from "next/link";

import { ECOSYSTEM_SITES, INFO_PAGES, INSTAGRAM_URL, TOOL_PAGES } from "@/lib/site";

import { Logo } from "./Header";

export function Footer() {
  return (
    <footer className="mt-20 border-t border-border bg-surface">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:grid-cols-2 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <Logo />
          <p className="mt-3 max-w-sm text-sm text-muted">
            Private reference comparison, file extraction and writing checks. Results are heuristic signals for human review, never a verdict.
          </p>
          <p className="mt-3 text-sm text-muted">
            Contact: <a className="underline hover:text-text" href="mailto:sortssupport@gmail.com">sortssupport@gmail.com</a>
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
        <nav aria-label="More free tools from SortsToolStack">
          <h2 className="mb-3 text-sm font-semibold">More Free Tools from SortsToolStack</h2>
          <ul className="space-y-2 text-sm text-muted">
            {ECOSYSTEM_SITES.map((link) => (
              <li key={link.href}>
                <a href={link.href} target="_blank" rel="noopener" className="break-words hover:text-text">
                  {link.name}
                </a>
              </li>
            ))}
          </ul>
          <h2 className="mb-3 mt-6 text-sm font-semibold">Social</h2>
          <ul className="space-y-2 text-sm text-muted">
            <li>
              <a href={INSTAGRAM_URL} target="_blank" rel="noopener noreferrer" className="hover:text-text">
                Instagram
              </a>
            </li>
            <li>YouTube — Coming soon</li>
          </ul>
        </nav>
      </div>
      <div className="border-t border-border py-5 text-center text-xs text-muted">
        PLAGIX. Similarity is not proof of plagiarism; browser-only mode makes no AI-authorship determination.
      </div>
    </footer>
  );
}
