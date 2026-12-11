import { absoluteUrl, INFO_PAGES, SITE, TOOL_PAGES } from "./site";

const urls = [
  { path: "/", priority: "1.0", changeFrequency: "monthly" },
  ...TOOL_PAGES.map((tool) => ({ path: `/${tool.slug}`, priority: "0.8", changeFrequency: "monthly" })),
  ...INFO_PAGES.map((page) => ({ path: page.path, priority: "0.4", changeFrequency: "yearly" })),
];

function escapeXml(value: string) {
  return value.replace(/[<>&'"]/g, (character) => {
    const entities: Record<string, string> = {
      "<": "&lt;",
      ">": "&gt;",
      "&": "&amp;",
      "'": "&apos;",
      '"': "&quot;",
    };
    return entities[character];
  });
}

export function sitemapUrlsetXml() {
  const entries = urls
    .map(
      ({ path, priority, changeFrequency }) =>
        `  <url>\n    <loc>${escapeXml(absoluteUrl(path))}</loc>\n    <lastmod>${SITE.contentUpdated}</lastmod>\n    <changefreq>${changeFrequency}</changefreq>\n    <priority>${priority}</priority>\n  </url>`,
    )
    .join("\n");

  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${entries}\n</urlset>\n`;
}

export function sitemapIndexXml() {
  return `<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <sitemap>\n    <loc>${escapeXml(absoluteUrl("/sitemap-0.xml"))}</loc>\n    <lastmod>${SITE.contentUpdated}</lastmod>\n  </sitemap>\n</sitemapindex>\n`;
}
