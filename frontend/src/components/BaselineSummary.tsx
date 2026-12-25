"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Baseline } from "@/lib/api";
import type { Language } from "@/lib/settings";

const NAMES: Record<Language, string> = { en: "English", ta: "Tamil" };

/** Baselines per language for the dashboard. Languages are never combined (ADR-002). */
export function BaselineSummary() {
  const [items, setItems] = useState<Baseline[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api
      .baselines()
      .then(setItems)
      .catch(() => setFailed(true));
  }, []);

  if (failed) return <p className="hint">Could not load your baselines.</p>;
  if (items === null) return <p role="status">Loading baselines</p>;

  return (
    <section aria-labelledby="baselines-title">
      <h2 id="baselines-title">Your baselines</h2>
      <ul className="baseline-list">
        {(["en", "ta"] as Language[]).map((lang) => {
          const b = items.find((x) => x.language === lang);
          return (
            <li key={lang} className="metric">
              <span className="baseline-lang">{NAMES[lang]}</span>
              {b ? (
                <span data-testid={`baseline-${lang}`}>
                  {Math.round(b.effective_wpm)} Effective WPM · {Math.round(b.wpm)} WPM ·{" "}
                  {Math.round(b.accuracy * 100)}% comprehension
                </span>
              ) : (
                <span className="muted">Not calibrated yet</span>
              )}
              <Link href={`/calibrate?language=${lang}`} className="btn">
                {b ? `Recalibrate ${NAMES[lang]}` : `Calibrate ${NAMES[lang]}`}
              </Link>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
