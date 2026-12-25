"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError, type CalibrationProgress } from "@/lib/api";
import type { Language } from "@/lib/settings";

const NAMES: Record<Language, string> = { en: "English", ta: "Tamil" };

export function CalibrationStart({ language }: { language: Language }) {
  const [progress, setProgress] = useState<CalibrationProgress | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setProgress(null);
    api
      .calibration(language)
      .then((p) => !cancelled && setProgress(p))
      .catch((err) => !cancelled && setError(err instanceof ApiError ? err.message : "Could not load calibration."));
    return () => {
      cancelled = true;
    };
  }, [language]);

  return (
    <main className="card">
      <h1>Calibrate your {NAMES[language]} baseline</h1>
      <p>
        Read {progress?.needed ?? 3} short passages at your normal pace, then answer a few questions after each one.
        Oryva uses the results as your starting point, and compares later readings in {NAMES[language]} with it.
      </p>
      <ul className="hint">
        <li>Calibration uses paragraph mode. Read the way you usually read; do not rush.</li>
        <li>The timer stops when you pause or switch tabs.</li>
        {language === "ta" ? <li>The Tamil passages and questions have not been reviewed yet, so this baseline is provisional.</li> : null}
      </ul>

      {error ? (
        <p className="error banner" role="alert">
          {error}
        </p>
      ) : null}
      {progress === null && !error ? <p role="status">Loading</p> : null}
      {progress ? (
        <>
          <p role="status" data-testid="calibration-progress">
            {progress.baseline
              ? `Current baseline: ${Math.round(progress.baseline.effective_wpm)} Effective WPM. Reading more calibration passages updates it.`
              : `${progress.done} of ${progress.needed} passages done.`}
          </p>
          <progress max={progress.needed} value={progress.done} aria-label="Calibration passages done" />
          <div className="actions">
            <Link href="/dashboard" className="btn">
              Back to dashboard
            </Link>
            {progress.next_passage_id ? (
              <Link
                href={`/read/${encodeURIComponent(progress.next_passage_id)}?mode=paragraph&purpose=calibration`}
                className="btn primary"
              >
                {progress.done === 0 ? "Start calibration" : "Read the next passage"}
              </Link>
            ) : (
              <p className="hint">No {NAMES[language]} passages with questions are available yet.</p>
            )}
          </div>
        </>
      ) : null}
    </main>
  );
}
