import type { Baseline, ReadingResult } from "./api";
import type { Language } from "./settings";

export type NextStep =
  | { kind: "calibrate"; language: Language }
  | { kind: "continue"; last: ReadingResult | null };

/**
 * The dashboard's "next step". Calibrate when the reader has no baseline in their reading language;
 * otherwise continue reading. Uses only data the API already returns.
 */
export function nextStep(language: Language, baselines: Baseline[], history: ReadingResult[]): NextStep {
  if (!baselines.some((b) => b.language === language)) return { kind: "calibrate", language };
  return { kind: "continue", last: latestFinished(history) };
}

function finishedTime(r: ReadingResult): number {
  return r.finished_at ? Date.parse(r.finished_at) : Number.NaN;
}

/** Finished sessions, newest first. The API already sorts them; this keeps the order explicit. */
export function recentSessions(history: ReadingResult[], limit = 5): ReadingResult[] {
  return history
    .filter((r) => r.finished_at && !Number.isNaN(finishedTime(r)))
    .sort((a, b) => finishedTime(b) - finishedTime(a))
    .slice(0, limit);
}

export function latestFinished(history: ReadingResult[]): ReadingResult | null {
  return recentSessions(history, 1)[0] ?? null;
}

/**
 * Latest reading that can be compared with a baseline's WPM: same language, paragraph mode,
 * practice, not assisted, with a WPM. RSVP pace is set by the reader, so it is not compared (ADR-005).
 */
export function comparableReading(language: Language, history: ReadingResult[]): ReadingResult | null {
  return (
    recentSessions(history, history.length).find(
      (r) => r.language === language && r.mode === "paragraph" && r.purpose === "practice" && !r.assisted && r.wpm !== null,
    ) ?? null
  );
}

/** Percentage change, rounded to one decimal, like the backend's change_vs_baseline_percent. */
export function changePercent(value: number, baseline: number): number | null {
  if (!(baseline > 0) || !Number.isFinite(value)) return null;
  return Math.round(((value - baseline) / baseline) * 1000) / 10;
}

export function signedPercent(value: number): string {
  return `${value > 0 ? "+" : ""}${value}%`;
}
