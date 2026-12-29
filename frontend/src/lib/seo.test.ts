import { describe, expect, it } from "vitest";
import { metadata as activitiesMeta } from "@/app/activities/layout";
import { metadata as calibrateMeta } from "@/app/calibrate/layout";
import { metadata as dashboardMeta } from "@/app/dashboard/layout";
import { metadata as onboardingMeta } from "@/app/onboarding/layout";
import { metadata as readMeta } from "@/app/read/layout";
import { metadata as settingsMeta } from "@/app/settings/layout";
import { robotsConfig, sitemapEntries } from "./crawl";
import { loadLibrary } from "./libraryData";
import { jsonLd, PRIVATE_ROBOTS, publicPageMetadata, rootMetadata } from "./seo";
import { siteUrl } from "./site";
import { FAQ } from "./siteContent";
import { homeJsonLd, libraryJsonLd } from "./structuredData";

const BASE = new URL("https://oryva.example");

describe("metadata", () => {
  it("uses NEXT_PUBLIC_SITE_URL as metadataBase, with a safe default", () => {
    expect(siteUrl("https://oryva.example").toString()).toBe("https://oryva.example/");
    expect(siteUrl(undefined).toString()).toBe("http://localhost:3000/");
    expect(siteUrl("").toString()).toBe("http://localhost:3000/");
    expect(siteUrl("not a url").toString()).toBe("http://localhost:3000/");
    expect(siteUrl("javascript:alert(1)").toString()).toBe("http://localhost:3000/");
    const root = rootMetadata(BASE);
    expect(root.metadataBase?.toString()).toBe("https://oryva.example/");
    expect(root.title).toEqual({ default: "ORYVA: reading speed and comprehension practice", template: "%s · ORYVA" });
    expect(root.verification).toEqual({ google: "GuKPTRsDJPRUIV2JJxyTN_t5JxAiPAlGEkN7QZNrlN4" });
  });

  it("gives each public page its own title, description and canonical URL", () => {
    const pages = { home: "/", library: "/library", news: "/news", privacy: "/privacy" } as const;
    const titles = new Set<string>();
    const descriptions = new Set<string>();
    for (const [key, path] of Object.entries(pages)) {
      const m = publicPageMetadata(key as keyof typeof pages);
      expect(m.alternates?.canonical).toBe(path);
      expect(m.openGraph?.url).toBe(path);
      titles.add(JSON.stringify(m.title));
      descriptions.add(String(m.description));
      expect(String(m.description).length).toBeLessThanOrEqual(170);
      expect(m.robots).toBeUndefined();
    }
    expect(titles.size).toBe(4);
    expect(descriptions.size).toBe(4);
  });

  it.each([
    ["dashboard", dashboardMeta],
    ["read", readMeta],
    ["calibrate", calibrateMeta],
    ["activities", activitiesMeta],
    ["settings", settingsMeta],
    ["onboarding", onboardingMeta],
  ])("marks /%s noindex, nofollow", (_name, meta) => {
    expect(meta.robots).toEqual(PRIVATE_ROBOTS);
    expect(PRIVATE_ROBOTS).toMatchObject({ index: false, follow: false });
    expect(typeof meta.title).toBe("string");
  });
});

describe("robots and sitemap", () => {
  it("allows the public pages and disallows the app routes and /api", () => {
    const r = robotsConfig(BASE);
    const rule = Array.isArray(r.rules) ? r.rules[0] : r.rules;
    expect(rule.allow).toEqual(["/", "/library", "/news", "/privacy"]);
    expect(rule.disallow).toEqual(["/dashboard", "/read", "/calibrate", "/activities", "/tools", "/settings", "/onboarding", "/api/"]);
    expect(r.sitemap).toBe("https://oryva.example/sitemap.xml");
  });

  it("lists the 4 public URLs only", () => {
    expect(sitemapEntries(BASE).map((e) => e.url)).toEqual([
      "https://oryva.example/",
      "https://oryva.example/library",
      "https://oryva.example/news",
      "https://oryva.example/privacy",
    ]);
  });
});

describe("JSON-LD", () => {
  it("home page: WebApplication and FAQPage, valid JSON matching the FAQ on the page", () => {
    const parsed = JSON.parse(jsonLd(homeJsonLd(BASE)));
    expect(parsed.map((d: { "@type": string }) => d["@type"])).toEqual(["WebApplication", "FAQPage"]);
    expect(parsed[0].url).toBe("https://oryva.example/");
    expect(parsed[1].mainEntity).toHaveLength(FAQ.length);
    expect(parsed[1].mainEntity[0].acceptedAnswer.text).toBe(FAQ[0].answer);
  });

  it("library: CollectionPage with an ItemList of every English passage and its anchor", () => {
    const passages = loadLibrary();
    expect(passages.length).toBeGreaterThanOrEqual(3);
    const parsed = JSON.parse(jsonLd(libraryJsonLd(passages, BASE)));
    expect(parsed["@type"]).toBe("CollectionPage");
    expect(parsed.mainEntity["@type"]).toBe("ItemList");
    expect(parsed.mainEntity.itemListElement).toHaveLength(passages.length);
    expect(parsed.mainEntity.itemListElement[0].url).toBe(`https://oryva.example/library#${passages[0].slug}`);
  });

  it("escapes < so the data cannot close its script tag", () => {
    const out = jsonLd({ a: "</script><script>alert(1)</script>" });
    expect(out).not.toContain("</script>");
    expect(JSON.parse(out).a).toBe("</script><script>alert(1)</script>");
  });
});
