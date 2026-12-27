import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { JsonLd } from "@/components/JsonLd";
import { LibraryBrowser, LibraryList, PUBLIC_ESTIMATE_WPM } from "@/components/LibraryBrowser";
import { PublicShell } from "@/components/PublicShell";
import { loadLibrary } from "@/lib/libraryData";
import { publicPageMetadata } from "@/lib/seo";
import { libraryJsonLd } from "@/lib/structuredData";

// Canonical is always /library, also for filtered views such as /library?length=short.
export const metadata: Metadata = publicPageMetadata("library");

export default function LibraryPage() {
  const passages = loadLibrary();
  return (
    <PublicShell current="/library">
      <JsonLd data={libraryJsonLd(passages)} />
      <main className="library">
        <h1>Passage library</h1>
        <p className="tagline">
          The English passages you can read in ORYVA. Each one is a public-domain text with its source, a word count,
          and an estimated reading time at {PUBLIC_ESTIMATE_WPM} words per minute. After reading, the app asks four
          questions written from the passage.
        </p>
        <p className="hint">
          Passages in the 10 other languages are available after you <Link href="/register">create an account</Link>.
        </p>
        {/* Static HTML lists every passage; the client version applies filters from the query string. */}
        <Suspense fallback={<LibraryList passages={passages} filter={{ length: null, source: null }} />}>
          <LibraryBrowser passages={passages} />
        </Suspense>
      </main>
    </PublicShell>
  );
}
