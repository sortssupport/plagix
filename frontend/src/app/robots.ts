import type { MetadataRoute } from "next";

import { absoluteUrl } from "@/lib/site";

export const dynamic = "force-static";

export default function robots(): MetadataRoute.Robots {
  return {
    host: "plagix.sortstoolstack.in",
    rules: [
      {
        userAgent: "*",
        allow: ["/", "/sitemap-index.xml", "/sitemap-0.xml"],
      },
    ],
    sitemap: absoluteUrl("/sitemap-index.xml"),
  };
}
