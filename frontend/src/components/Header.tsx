import Image from "next/image";
import Link from "next/link";

import { PRIMARY_NAV, TOOL_PAGES } from "@/lib/site";

import { ThemeToggle } from "./ThemeToggle";

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2 font-bold tracking-tight" aria-label="PLAGIX Plagiarism & AI Detector, home">
      <Image src="/brand/plagix-mark.png" alt="" width={45} height={32} priority className="h-8 w-auto" />
      <span className="text-lg tracking-wide">PLAGIX</span>
    </Link>
  );
}

export function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-surface/90 backdrop-blur">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:rounded focus:bg-surface focus:px-3 focus:py-2">
        Skip to content
      </a>
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4">
        <Logo />
        <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
          {PRIMARY_NAV.map((n) => (
            <Link key={n.href} href={n.href} className="rounded-lg px-3 py-2 text-sm font-medium text-muted hover:bg-surface-2 hover:text-text">
              {n.label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-1">
          <ThemeToggle />
          {/* Mobile menu: <details> works without JavaScript */}
          <details className="relative md:hidden">
            <summary className="flex h-10 w-10 cursor-pointer list-none items-center justify-center rounded-lg hover:bg-surface-2" aria-label="Open menu">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                <path d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </summary>
            <nav aria-label="Mobile" className="absolute right-0 mt-2 w-64 rounded-xl border border-border bg-surface p-2 shadow-lg">
              {TOOL_PAGES.map((t) => (
                <Link key={t.slug} href={`/${t.slug}`} className="block rounded-lg px-3 py-2 text-sm hover:bg-surface-2">
                  {t.navLabel}
                </Link>
              ))}
              <Link href="/faq" className="block rounded-lg px-3 py-2 text-sm hover:bg-surface-2">
                FAQ
              </Link>
            </nav>
          </details>
        </div>
      </div>
    </header>
  );
}
