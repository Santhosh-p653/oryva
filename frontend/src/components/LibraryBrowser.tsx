"use client";

import { BookOpen, Clock, ExternalLink, FileText } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { estimateLabel } from "@/lib/estimate";
import { LENGTH_LABELS, type LengthTag, type LibraryPassage } from "@/lib/library";

/** Target speed used for the public estimate. It matches the app's default target (lib/settings.ts). */
export const PUBLIC_ESTIMATE_WPM = 200;

export interface LibraryFilter {
  length: LengthTag | null;
  source: string | null;
}

const LENGTHS: LengthTag[] = ["short", "medium", "long"];

export function parseFilter(params: { get(name: string): string | null } | null, passages: LibraryPassage[]): LibraryFilter {
  const length = params?.get("length") ?? null;
  const source = params?.get("source") ?? null;
  return {
    length: LENGTHS.includes(length as LengthTag) ? (length as LengthTag) : null,
    source: source && passages.some((p) => p.sourceSlug === source) ? source : null,
  };
}

export function applyFilter(passages: LibraryPassage[], f: LibraryFilter): LibraryPassage[] {
  return passages.filter((p) => (!f.length || p.length === f.length) && (!f.source || p.sourceSlug === f.source));
}

function href(f: LibraryFilter): string {
  const q = new URLSearchParams();
  if (f.length) q.set("length", f.length);
  if (f.source) q.set("source", f.source);
  const s = q.toString();
  return s ? `/library?${s}` : "/library";
}

function Chip({ to, active, children }: { to: LibraryFilter; active: boolean; children: React.ReactNode }) {
  return (
    <li>
      <Link href={href(to)} className="chip" aria-current={active ? "true" : undefined} scroll={false}>
        {children}
      </Link>
    </li>
  );
}

/** Filters, then one section per source, then each passage with a short anchor. */
export function LibraryList({ passages, filter }: { passages: LibraryPassage[]; filter: LibraryFilter }) {
  const sources = Array.from(new Map(passages.map((p) => [p.sourceSlug, p.source])).entries());
  const shown = applyFilter(passages, filter);
  const lengthsPresent = LENGTHS.filter((l) => passages.some((p) => p.length === l));

  return (
    <>
      <nav aria-label="Filter passages" className="filters">
        <div className="filter-group">
          <p className="filter-label" id="filter-length">
            Length
          </p>
          <ul aria-labelledby="filter-length">
            <Chip to={{ ...filter, length: null }} active={!filter.length}>
              All lengths
            </Chip>
            {lengthsPresent.map((l) => (
              <Chip key={l} to={{ ...filter, length: l }} active={filter.length === l}>
                {LENGTH_LABELS[l]}
              </Chip>
            ))}
          </ul>
        </div>
        <div className="filter-group">
          <p className="filter-label" id="filter-source">
            Source
          </p>
          <ul aria-labelledby="filter-source">
            <Chip to={{ ...filter, source: null }} active={!filter.source}>
              All sources
            </Chip>
            {sources.map(([slug, name]) => (
              <Chip key={slug} to={{ ...filter, source: slug }} active={filter.source === slug}>
                {name}
              </Chip>
            ))}
          </ul>
        </div>
      </nav>

      <p className="muted" role="status" aria-live="polite">
        Showing {shown.length} of {passages.length} passages.
      </p>
      {shown.length === 0 ? (
        <div className="empty-state">
          <p>No passage matches these filters.</p>
          <Link href="/library" className="btn" scroll={false}>
            Show all passages
          </Link>
        </div>
      ) : null}

      {sources.map(([slug, name]) => {
        const items = shown.filter((p) => p.sourceSlug === slug);
        if (items.length === 0) return null;
        const first = items[0];
        return (
          <section key={slug} aria-labelledby={`source-${slug}`} className="library-section">
            <h2 id={`source-${slug}`}>{name}</h2>
            <p className="muted">
              {first.author}.{" "}
              <a href={first.sourceUrl} rel="noopener" target="_blank">
                {name} on Internet Archive
                <ExternalLink size={20} strokeWidth={1.75} aria-hidden="true" className="inline-icon" />
                <span className="visually-hidden"> (opens in a new tab)</span>
              </a>
            </p>
            <ul className="library-list">
              {items.map((p) => (
                <li key={p.id}>
                  <article id={p.slug} aria-labelledby={`${p.slug}-title`} className="card library-item">
                    <h3 id={`${p.slug}-title`}>
                      <a href={`#${p.slug}`} className="anchor-link">
                        {p.title}
                      </a>
                    </h3>
                    <p className="passage-facts">
                      <span>
                        <FileText size={20} strokeWidth={1.75} aria-hidden="true" /> {p.wordCount} words
                      </span>
                      <span>
                        <Clock size={20} strokeWidth={1.75} aria-hidden="true" /> {estimateLabel(p.wordCount, PUBLIC_ESTIMATE_WPM)}
                      </span>
                      <span className="tag-pill">{LENGTH_LABELS[p.length].split(" (")[0]}</span>
                    </p>
                    <p className="library-excerpt" lang="en">
                      {p.excerpt}
                    </p>
                    <p className="hint">{p.license}</p>
                    <Link href={`/read/${encodeURIComponent(p.id)}`} className="btn" rel="nofollow">
                      <BookOpen size={20} strokeWidth={1.75} aria-hidden="true" />
                      <span>
                        Read &ldquo;{p.title}&rdquo; in ORYVA
                      </span>
                    </Link>
                  </article>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </>
  );
}

/** Reads the filter from the query string. The canonical URL stays /library (see app/library/page.tsx). */
export function LibraryBrowser({ passages }: { passages: LibraryPassage[] }) {
  const params = useSearchParams();
  return <LibraryList passages={passages} filter={parseFilter(params, passages)} />;
}
