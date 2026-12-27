/**
 * Shapes and pure helpers for the public /library page. Loading from disk is in libraryData.ts (server only),
 * so this module is safe to import from client components.
 */

export interface LibraryPassage {
  id: string;
  slug: string;
  title: string;
  excerpt: string;
  wordCount: number;
  length: LengthTag;
  source: string;
  sourceSlug: string;
  author: string;
  sourceUrl: string;
  license: string;
}

export type LengthTag = "short" | "medium" | "long";

export const LENGTH_LABELS: Record<LengthTag, string> = {
  short: "Short (under 200 words)",
  medium: "Medium (200 to 399 words)",
  long: "Long (400 words or more)",
};

export interface RawPassage {
  id: string;
  language: string;
  title: string;
  text: string;
  source_title: string;
  source_author: string;
  source_url: string;
  license: string;
}

/**
 * Word count for English, following ADR-002: NFC, split on whitespace, drop tokens with no letter or digit.
 * The backend computes the stored count the same way; this copy is only for the public page.
 */
export function countWords(text: string): number {
  return text
    .normalize("NFC")
    .split(/\s+/)
    .filter((t) => /[\p{L}\p{N}]/u.test(t)).length;
}

export function lengthTag(words: number): LengthTag {
  if (words < 200) return "short";
  if (words < 400) return "medium";
  return "long";
}

/** Short anchor from the title: "The Fox and the Grapes" -> "fox-and-the-grapes". */
export function slugify(title: string): string {
  return title
    .normalize("NFKD")
    .toLowerCase()
    .replace(/^(the|a|an)\s+/, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 64);
}

/** Source name without the edition detail in brackets. */
export function sourceName(sourceTitle: string): string {
  return sourceTitle.replace(/\s*\(.*\)\s*$/, "").replace(/,\s*with pictures.*$/i, "").trim();
}

function excerpt(text: string, words = 40): string {
  const tokens = text.replace(/\s+/g, " ").trim().split(" ");
  return tokens.length <= words ? tokens.join(" ") : `${tokens.slice(0, words).join(" ")} …`;
}

export function toLibrary(raw: RawPassage[]): LibraryPassage[] {
  const used = new Set<string>();
  return raw
    .filter((p) => p.language === "en")
    .map((p) => {
      let slug = slugify(p.title) || p.id;
      while (used.has(slug)) slug = `${slug}-2`;
      used.add(slug);
      const wordCount = countWords(p.text);
      const source = sourceName(p.source_title);
      return {
        id: p.id,
        slug,
        title: p.title,
        excerpt: excerpt(p.text),
        wordCount,
        length: lengthTag(wordCount),
        source,
        sourceSlug: slugify(source),
        author: p.source_author,
        sourceUrl: p.source_url,
        license: p.license,
      };
    });
}
