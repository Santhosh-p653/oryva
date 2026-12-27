import type { MetadataRoute } from "next";
import { absoluteUrl, PRIVATE_PATHS, PUBLIC_PATHS, siteUrl } from "./site";

/** robots.txt: the three public pages are allowed; the app routes and the API are not crawled. */
export function robotsConfig(base: URL = siteUrl()): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: [...PUBLIC_PATHS],
        disallow: [...PRIVATE_PATHS, "/api/"],
      },
    ],
    sitemap: absoluteUrl("/sitemap.xml", base),
  };
}

/** sitemap.xml: the public pages only. */
export function sitemapEntries(base: URL = siteUrl()): MetadataRoute.Sitemap {
  return PUBLIC_PATHS.map((path) => ({
    url: absoluteUrl(path, base),
    changeFrequency: "monthly",
    priority: path === "/" ? 1 : 0.7,
  }));
}
