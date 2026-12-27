"use client";

import { Clock, FileText } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError, type PassageSummary } from "@/lib/api";
import { estimateLabel } from "@/lib/estimate";
import { SectionSkeleton } from "./Skeleton";
import { LANGUAGES, languageLabel, type Language, type Mode, type Settings } from "@/lib/settings";

export function PassagePicker({ settings }: { settings: Settings }) {
  const [language, setLanguage] = useState<Language>(settings.language_preference);
  // "oral" is read-aloud practice (Saaras). It is not a silent-reading mode and never feeds baselines.
  const [mode, setMode] = useState<Mode | "oral">(settings.default_mode);
  const [items, setItems] = useState<PassageSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setItems(null);
    api
      .listPassages(language)
      .then((list) => !cancelled && setItems(list))
      .catch((err) => !cancelled && setError(err instanceof ApiError ? err.message : "Could not load passages."));
    return () => {
      cancelled = true;
    };
  }, [language]);

  return (
    <main className="card wide">
      <h1>Choose a passage</h1>
      <p className="muted">Pick a language and a reading mode, then a passage. Questions follow when the passage has them.</p>
      <div className="split picker-controls">
        <div className="field">
          <label htmlFor="pick-language">Language</label>
          <select id="pick-language" value={language} onChange={(e) => setLanguage(e.target.value as Language)}>
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {languageLabel(l)}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="pick-mode">Reading mode</label>
          <select id="pick-mode" value={mode} onChange={(e) => setMode(e.target.value as Mode | "oral")}>
            <option value="paragraph">Paragraph</option>
            <option value="rsvp">One word at a time</option>
            <option value="oral">Read aloud (oral reading)</option>
          </select>
        </div>
      </div>

      {error ? (
        <p className="error banner" role="alert">
          {error}
        </p>
      ) : null}
      {items === null && !error ? <SectionSkeleton label="Loading passages" lines={3} /> : null}
      {items && items.length === 0 ? (
        <div className="empty-state">
          <p>No passages in this language yet.</p>
          <button type="button" className="btn" onClick={() => setLanguage("en")}>
            Show English passages
          </button>
        </div>
      ) : null}
      {items && items.length > 0 ? (
        <ul className="passage-grid" aria-label="Passages">
          {items.map((p) => (
            <li key={p.id}>
              <Link
                className="passage-card"
                href={`/read/${encodeURIComponent(p.id)}?mode=${mode}`}
                lang={p.language}
              >
                <span className="passage-name">{p.title}</span>
                <span className="passage-facts" lang="en">
                  <span>
                    <FileText size={20} strokeWidth={1.75} aria-hidden="true" /> {p.word_count} words
                  </span>
                  <span>
                    <Clock size={20} strokeWidth={1.75} aria-hidden="true" /> {estimateLabel(p.word_count, settings.target_wpm)}
                  </span>
                </span>
                {p.review_status === "UNREVIEWED" ? (
                  <span className="hint" lang="en">
                    Text not yet reviewed
                  </span>
                ) : null}
              </Link>
            </li>
          ))}
        </ul>
      ) : null}
      {items && items.length > 0 ? (
        <p className="hint">Estimated time is the word count divided by your target speed. It is not a measurement.</p>
      ) : null}
    </main>
  );
}
