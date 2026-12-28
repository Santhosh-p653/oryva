"use client";

import { ExternalLink, Newspaper, Sparkles } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type DailyNewsResponse } from "@/lib/api";

const ALL = "All";

export function DailyNewsReader() {
  const [data, setData] = useState<DailyNewsResponse | null>(null);
  const [section, setSection] = useState<string>(ALL);
  const [error, setError] = useState<string | null>(null);
  const [fontSize, setFontSize] = useState<number>(17);

  useEffect(() => {
    let cancelled = false;
    api
      .dailyNews()
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load today's newspaper headlines right now. Try refreshing in a moment.");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const sections = data ? [ALL, ...data.sections] : [ALL];
  const visible = data
    ? section === ALL
      ? data.items
      : data.items.filter((item) => item.section === section)
    : [];

  return (
    <main className="prose-page news-page">
      <div className="news-header">
        <div>
          <p className="eyebrow">Daily reading habit</p>
          <h1>
            <Newspaper size={28} strokeWidth={1.75} aria-hidden="true" /> Daily newspaper
          </h1>
          <p className="tagline">
            Headlines from <strong>today and yesterday only</strong> across India, World, Science, and Business — with
            highlighted vocabulary to build modern English reading fluency.
          </p>
        </div>
        <div className="comfort-controls" role="group" aria-label="Text size">
          <button
            type="button"
            className="btn comfort-btn"
            aria-label="Decrease text size"
            onClick={() => setFontSize((s) => Math.max(14, s - 2))}
          >
            A−
          </button>
          <span className="muted" aria-live="polite">
            {fontSize}px
          </span>
          <button
            type="button"
            className="btn comfort-btn"
            aria-label="Increase text size"
            onClick={() => setFontSize((s) => Math.min(26, s + 2))}
          >
            A+
          </button>
        </div>
      </div>

      {sections.length > 1 ? (
        <nav aria-label="Newspaper sections" className="news-tabs">
          {sections.map((s) => (
            <button
              key={s}
              type="button"
              className={`btn news-tab${section === s ? " primary" : ""}`}
              aria-pressed={section === s}
              onClick={() => setSection(s)}
            >
              {s}
            </button>
          ))}
        </nav>
      ) : null}

      {error ? (
        <p className="error banner" role="alert">
          {error}
        </p>
      ) : null}

      {!data && !error ? (
        <p className="muted" role="status" aria-live="polite">
          Loading today&apos;s headlines…
        </p>
      ) : null}

      {data && visible.length === 0 ? (
        <div className="card">
          <p className="muted">
            No headlines matched the last 48 hours for this section right now. You can still read our curated stories in
            the <Link href="/library">passage library</Link>.
          </p>
        </div>
      ) : null}

      <div className="news-grid" style={{ fontSize: `${fontSize}px` }}>
        {visible.map((item) => (
          <article key={item.id} className="card news-card">
            <div className="news-meta">
              <span className={`badge${item.day_label === "Today" ? " badge-today" : ""}`}>{item.day_label}</span>
              <span className="muted">
                {item.section} · {item.source}
              </span>
            </div>
            <h2 className="news-title">{item.title}</h2>
            {item.summary ? <p className="news-summary">{item.summary}</p> : null}
            {item.vocabulary.length > 0 ? (
              <div className="vocab-row" aria-label="Vocabulary words">
                <span className="vocab-label">
                  <Sparkles size={14} strokeWidth={1.75} aria-hidden="true" /> Vocab:
                </span>
                {item.vocabulary.map((word) => (
                  <span key={word} className="vocab-chip">
                    {word}
                  </span>
                ))}
              </div>
            ) : null}
            <div className="news-actions">
              <a href={item.url} target="_blank" rel="noopener noreferrer" className="btn">
                <span>Read full article</span>
                <ExternalLink size={16} strokeWidth={1.75} aria-hidden="true" />
              </a>
            </div>
          </article>
        ))}
      </div>

      <p className="hint" style={{ marginTop: "1.5rem" }}>
        Headlines and short summaries come from public RSS feeds (The Hindu, BBC News). Oryva never republishes full
        articles — click <em>Read full article</em> to open the original publisher.
      </p>
    </main>
  );
}
