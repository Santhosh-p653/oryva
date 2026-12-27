import type { MetadataRoute } from "next";
import { robotsConfig } from "@/lib/crawl";

export default function robots(): MetadataRoute.Robots {
  return robotsConfig();
}
