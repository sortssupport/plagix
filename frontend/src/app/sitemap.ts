import type { MetadataRoute } from "next";

import { absoluteUrl, INFO_PAGES, SITE, TOOL_PAGES } from "@/lib/site";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  const lastModified = SITE.contentUpdated;
  return [
    { url: absoluteUrl("/"), lastModified, changeFrequency: "monthly", priority: 1 },
    ...TOOL_PAGES.map((t) => ({ url: absoluteUrl(`/${t.slug}`), lastModified, changeFrequency: "monthly" as const, priority: 0.8 })),
    ...INFO_PAGES.map((p) => ({ url: absoluteUrl(p.path), lastModified, changeFrequency: "yearly" as const, priority: 0.4 })),
  ];
}
