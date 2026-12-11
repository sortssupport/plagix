import type { Metadata } from "next";
import type { ReactNode } from "react";

import { absoluteUrl, SITE } from "@/lib/site";

import { Breadcrumbs, JsonLd } from "./seo";

export function infoMetadata(path: string, title: string, description: string): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { title, description, url: path, siteName: SITE.name },
    twitter: { card: "summary_large_image", title, description },
  };
}

export function InfoPage({ path, title, updated, children }: { path: string; title: string; updated?: string; children: ReactNode }) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      <Breadcrumbs items={[{ name: title, path }]} />
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "WebPage",
          name: title,
          url: absoluteUrl(path),
        }}
      />
      <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">{title}</h1>
      {updated && <p className="mt-2 text-sm text-muted">Last updated: {updated}</p>}
      <div className="prose-plagix mt-6">{children}</div>
    </div>
  );
}
