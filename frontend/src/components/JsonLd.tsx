import { jsonLd } from "@/lib/seo";

/** Structured data for search engines. Server component; the JSON is escaped by jsonLd(). */
export function JsonLd({ data }: { data: unknown }) {
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(data) }} />;
}
