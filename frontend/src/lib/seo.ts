import type { Metadata } from "next";
import { absoluteUrl, GOOGLE_SITE_VERIFICATION, PRIVATE_PATHS, PUBLIC_PATHS, SITE_NAME, siteUrl } from "./site";

/** Every private page is kept out of search results, and its links are not followed. */
export const PRIVATE_ROBOTS: NonNullable<Metadata["robots"]> = {
  index: false,
  follow: false,
  googleBot: { index: false, follow: false },
};

export const DEFAULT_DESCRIPTION =
  "ORYVA is a reading practice app. It times your reading, checks comprehension with questions, and compares each result with your own baseline, in English and 10 Indian languages.";

export function rootMetadata(base: URL = siteUrl()): Metadata {
  return {
    metadataBase: base,
    applicationName: SITE_NAME,
    title: { default: `${SITE_NAME}: reading speed and comprehension practice`, template: `%s · ${SITE_NAME}` },
    description: DEFAULT_DESCRIPTION,
    openGraph: { type: "website", siteName: SITE_NAME, locale: "en_US" },
    twitter: { card: "summary_large_image" },
    verification: { google: GOOGLE_SITE_VERIFICATION },
    formatDetection: { telephone: false, email: false, address: false },
  };
}

interface PublicPage {
  path: (typeof PUBLIC_PATHS)[number];
  title: string;
  description: string;
}

/** Title and description for each public page. Titles are short; the template adds "· ORYVA". */
export const PUBLIC_PAGES = {
  home: {
    path: "/",
    title: "Reading speed and comprehension practice",
    description:
      "Practise reading with a timer and comprehension questions. ORYVA shows words per minute, comprehension and Effective WPM as separate numbers, against your own baseline.",
  },
  library: {
    path: "/library",
    title: "Passage library",
    description:
      "Public-domain English reading passages used in ORYVA, with word counts, estimated reading times, and sources. Filter by length or source.",
  },
  news: {
    path: "/news",
    title: "Daily newspaper reader",
    description:
      "Today and yesterday's headlines from public news RSS feeds across India, World, Science, and Business, with highlighted vocabulary for daily reading practice.",
  },
  privacy: {
    path: "/privacy",
    title: "Privacy",
    description:
      "What ORYVA stores, what it sends to Sarvam AI and when, the session cookie it uses, and what you can delete.",
  },
} satisfies Record<string, PublicPage>;

export function publicPageMetadata(key: keyof typeof PUBLIC_PAGES): Metadata {
  const page = PUBLIC_PAGES[key];
  // The home page uses the full brand title; the others use the template.
  const title = key === "home" ? { absolute: `${SITE_NAME}: ${page.title.toLowerCase()}` } : page.title;
  const ogTitle = key === "home" ? `${SITE_NAME}: ${page.title.toLowerCase()}` : `${page.title} · ${SITE_NAME}`;
  return {
    title,
    description: page.description,
    alternates: { canonical: page.path },
    openGraph: { type: "website", siteName: SITE_NAME, locale: "en_US", url: page.path, title: ogTitle, description: page.description },
    twitter: { card: "summary_large_image", title: ogTitle, description: page.description },
  };
}

/** Metadata for a signed-in route (or the sign-in pages): its own title, never indexed. */
export function privatePageMetadata(title: string): Metadata {
  return { title, robots: PRIVATE_ROBOTS };
}

export { PRIVATE_PATHS, PUBLIC_PATHS };

/** Serialises JSON-LD for a <script> tag. "<" is escaped so the text cannot close the tag. */
export function jsonLd(data: unknown): string {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

export { absoluteUrl };
