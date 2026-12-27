/** Estimated reading time for passage cards: words divided by the reader's target WPM. Not a measurement. */
export function estimatedReadingMs(words: number, targetWpm: number): number {
  if (!Number.isFinite(words) || words < 0) throw new Error("words must be zero or more");
  if (!Number.isFinite(targetWpm) || targetWpm <= 0) throw new Error("targetWpm must be positive");
  return (words / targetWpm) * 60_000;
}

export function formatEstimate(ms: number): string {
  const minutes = ms / 60_000;
  if (minutes < 1) return "Under 1 min";
  return `About ${Math.round(minutes)} min`;
}

/** "About 2 min at 200 WPM". */
export function estimateLabel(words: number, targetWpm: number): string {
  return `${formatEstimate(estimatedReadingMs(words, targetWpm))} at ${targetWpm} WPM`;
}
