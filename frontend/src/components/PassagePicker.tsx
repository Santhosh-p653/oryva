"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError, type PassageSummary } from "@/lib/api";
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
    <main className="card">
      <h1>Choose a passage</h1>
      <div className="split">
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
      {items === null && !error ? <p role="status">Loading passages</p> : null}
      {items && items.length === 0 ? <p>No passages in this language yet.</p> : null}
      {items && items.length > 0 ? (
        <ul className="passage-list" aria-label="Passages">
          {items.map((p) => (
            <li key={p.id}>
              <Link
                className="passage-link"
                href={`/read/${encodeURIComponent(p.id)}?mode=${mode}`}
                lang={p.language}
              >
                <span className="passage-name">{p.title}</span>
                <span className="muted" lang="en">
                  {p.word_count} words{p.review_status === "UNREVIEWED" ? " · text not yet reviewed" : ""}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      ) : null}
      <p className="muted">
        <Link href="/dashboard">Back to dashboard</Link>
      </p>
    </main>
  );
}
