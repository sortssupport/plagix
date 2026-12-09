import type { Metadata } from "next";

import { AdSlot } from "./AdSlot";
import { Analyzer } from "./analyzer/Analyzer";
import { ToolCards } from "./marketing";
import { Breadcrumbs, Faq, JsonLd } from "./seo";
import { absoluteUrl, SITE, TOOL_PAGES } from "@/lib/site";

export function toolPage(slug: string) {
  const page = TOOL_PAGES.find((t) => t.slug === slug);
  if (!page) throw new Error(`Unknown tool page ${slug}`);
  return page;
}

export function toolMetadata(slug: string): Metadata {
  const t = toolPage(slug);
  return {
    title: t.title,
    description: t.description,
    alternates: { canonical: `/${t.slug}` },
    openGraph: { title: t.title, description: t.description, url: `/${t.slug}`, siteName: SITE.name, type: "website" },
    twitter: { card: "summary_large_image", title: t.title, description: t.description },
  };
}

export function ToolPageTemplate({ slug }: { slug: string }) {
  const t = toolPage(slug);
  return (
    <div className="mx-auto max-w-5xl px-4 py-10">
      <Breadcrumbs items={[{ name: t.h1, path: `/${t.slug}` }]} />
      <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">{t.h1}</h1>
      <p className="mt-3 max-w-3xl text-lg text-muted">{t.intro}</p>
      <div className="mt-8">
        <Analyzer defaultChecks={t.checks} />
      </div>
      <article className="prose-plagix mx-auto mt-14 max-w-3xl">
        {t.sections.map((s) => (
          <section key={s.heading}>
            <h2>{s.heading}</h2>
            {s.body.map((b) => (
              <p key={b.slice(0, 40)}>{b}</p>
            ))}
          </section>
        ))}
      </article>
      <AdSlot slot={`tool-${t.slug}`} className="mx-auto mt-12 max-w-3xl" />
      <div className="mt-14">
        <Faq items={t.faq} />
      </div>
      <section className="mt-16">
        <h2 className="mb-5 text-xl font-bold">Other checkers</h2>
        <ToolCards exclude={t.slug} />
      </section>
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "WebApplication",
          name: `PLAGIX ${t.h1}`,
          url: absoluteUrl(`/${t.slug}`),
          applicationCategory: "EducationalApplication",
          operatingSystem: "Any (web browser)",
          description: t.description,
        }}
      />
    </div>
  );
}
