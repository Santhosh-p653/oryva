import type { MetadataRoute } from "next";
import { sitemapEntries } from "@/lib/crawl";

export default function sitemap(): MetadataRoute.Sitemap {
  return sitemapEntries();
}
