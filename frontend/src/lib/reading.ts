export type Clock = () => number;

const defaultClock: Clock = () => (typeof performance !== "undefined" ? performance.now() : Date.now());

/**
 * Measures active reading time. Paused time is not counted (ADR-002).
 * The clock is injectable so tests can control time.
 */
export class ActiveTimer {
  private startedAt: number | null = null;
  private accumulated = 0;

  constructor(private readonly clock: Clock = defaultClock) {}

  get running(): boolean {
    return this.startedAt !== null;
  }

  start(): void {
    if (this.startedAt === null) this.startedAt = this.clock();
  }

  pause(): void {
    if (this.startedAt !== null) {
      this.accumulated += this.clock() - this.startedAt;
      this.startedAt = null;
    }
  }

  elapsedMs(): number {
    const live = this.startedAt !== null ? this.clock() - this.startedAt : 0;
    return Math.round(this.accumulated + live);
  }
}

/** Display time per word in RSVP mode. A constant interval keeps the measured WPM exact. */
export function rsvpIntervalMs(wpm: number): number {
  if (!(wpm > 0)) throw new Error("wpm must be positive");
  return 60_000 / wpm;
}

export function formatDuration(ms: number): string {
  const total = Math.max(0, Math.round(ms / 1000));
  const minutes = Math.floor(total / 60);
  const seconds = total % 60;
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

export const MIN_ACTIVE_MS = 1_000; // mirrors backend/app/schemas.py
