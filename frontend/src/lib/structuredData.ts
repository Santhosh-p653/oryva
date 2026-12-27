import type { LibraryPassage } from "./library";
import { PUBLIC_PAGES } from "./seo";
import { absoluteUrl, SITE_NAME, siteUrl } from "./site";
import { FAQ } from "./siteContent";

/** Home page JSON-LD: the web application and its FAQ (the same text as on the page). */
export function homeJsonLd(base: URL = siteUrl()) {
  return [
    {
      "@context": "https://schema.org",
      "@type": "WebApplication",
      name: SITE_NAME,
      url: absoluteUrl("/", base),
      description: PUBLIC_PAGES.home.description,
      applicationCategory: "EducationalApplication",
      operatingSystem: "Any (web browser)",
      inLanguage: ["en", "hi", "bn", "ta", "te", "kn", "ml", "mr", "gu", "pa", "or"],
    },
    {
      "@context": "https://schema.org",
      "@type": "FAQPage",
      mainEntity: FAQ.map((f) => ({
        "@type": "Question",
        name: f.question,
        acceptedAnswer: { "@type": "Answer", text: f.answer },
      })),
    },
  ];
}

/** /library JSON-LD: a collection page with an item list of the passages, each linked by its anchor. */
export function libraryJsonLd(passages: LibraryPassage[], base: URL = siteUrl()) {
  return {
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    name: `${PUBLIC_PAGES.library.title} · ${SITE_NAME}`,
    url: absoluteUrl("/library", base),
    description: PUBLIC_PAGES.library.description,
    inLanguage: "en",
    mainEntity: {
      "@type": "ItemList",
      numberOfItems: passages.length,
      itemListElement: passages.map((p, i) => ({
        "@type": "ListItem",
        position: i + 1,
        url: absoluteUrl(`/library#${p.slug}`, base),
        name: p.title,
        item: {
          "@type": "CreativeWork",
          name: p.title,
          author: { "@type": "Person", name: p.author },
          inLanguage: "en",
          isBasedOn: p.sourceUrl,
          wordCount: p.wordCount,
        },
      })),
    },
  };
}
