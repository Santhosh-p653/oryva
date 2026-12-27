"use client";

import { ChartLine } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Baseline, type ReadingResult } from "@/lib/api";
import { changePercent, comparableReading, signedPercent } from "@/lib/nextStep";
import { LANGUAGE_NAMES as NAMES, LANGUAGES } from "@/lib/settings";
import { SectionSkeleton } from "./Skeleton";

interface Props {
  /** Baselines already loaded by the page. When missing, the component loads them itself. */
  initial?: Baseline[];
  /** Reading history, used to show the latest comparable reading against each baseline. */
  history?: ReadingResult[];
}

/** Baselines per language for the dashboard. Languages are never combined (ADR-002). */
export function BaselineSummary({ initial, history = [] }: Props) {
  const [items, setItems] = useState<Baseline[] | null>(initial ?? null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (initial) return;
    api
      .baselines()
      .then(setItems)
      .catch(() => setFailed(true));
  }, [initial]);

  if (failed) return <p className="hint">Could not load your baselines.</p>;
  if (items === null) return <SectionSkeleton label="Loading baselines" />;

  const calibrated = LANGUAGES.filter(({ code }) => items.some((b) => b.language === code));
  const others = LANGUAGES.filter(({ code }) => !items.some((b) => b.language === code));

  return (
    <section aria-labelledby="baselines-title" className="dash-section">
      <h2 id="baselines-title">
        <ChartLine size={24} strokeWidth={1.75} aria-hidden="true" /> Your baselines
      </h2>
      {calibrated.length === 0 ? (
        <p className="muted">No baseline yet. Calibrate a language to set your starting point.</p>
      ) : (
        <ul className="baseline-tiles">
          {calibrated.map(({ code: lang }) => {
            const b = items.find((x) => x.language === lang)!;
            const latest = comparableReading(lang, history);
            const change = latest?.wpm != null ? changePercent(latest.wpm, b.wpm) : null;
            return (
              <li key={lang} className="baseline-tile">
                <h3>{NAMES[lang]}</h3>
                <p className="baseline-numbers" data-testid={`baseline-${lang}`}>
                  <span>
                    <strong>{Math.round(b.effective_wpm)}</strong> Effective WPM
                  </span>{" "}
                  ·{" "}
                  <span>
                    <strong>{Math.round(b.wpm)}</strong> WPM
                  </span>{" "}
                  ·{" "}
                  <span>
                    <strong>{Math.round(b.accuracy * 100)}%</strong> comprehension
                  </span>
                </p>
                {latest && change !== null ? (
                  <p className="baseline-change" data-testid={`baseline-change-${lang}`}>
                    Latest paragraph practice: {Math.round(latest.wpm!)} WPM, {signedPercent(change)} against your
                    baseline WPM.{" "}
                    <span className="hint">Speed only; see each result for comprehension and Effective WPM.</span>
                  </p>
                ) : (
                  <p className="hint">No paragraph practice reading to compare yet.</p>
                )}
                <Link href={`/calibrate?language=${lang}`} className="btn">
                  {`Recalibrate ${NAMES[lang]}`}
                </Link>
              </li>
            );
          })}
        </ul>
      )}
      {others.length > 0 ? (
        <>
          <h3 className="baseline-others-title">{calibrated.length ? "Other languages" : "Languages"}</h3>
          <ul className="baseline-list">
            {others.map(({ code: lang }) => (
              <li key={lang} className="baseline-row">
                <span className="baseline-lang">{NAMES[lang]}</span>
                <span className="muted">Not calibrated yet</span>
                <Link href={`/calibrate?language=${lang}`} className="btn">
                  {`Calibrate ${NAMES[lang]}`}
                </Link>
              </li>
            ))}
          </ul>
        </>
      ) : null}
    </section>
  );
}
