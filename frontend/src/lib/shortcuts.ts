/** Keyboard shortcuts while reading. Space pauses or resumes; arrow keys change the RSVP pace. */

export type ReaderAction = "toggle" | "faster" | "slower";
export type ReaderMode = "paragraph" | "rsvp";

export interface KeyLike {
  key: string;
  altKey?: boolean;
  ctrlKey?: boolean;
  metaKey?: boolean;
  target?: EventTarget | null;
}

export const PACE_STEP = 10; // WPM per key press, same as the slider step

/** Typing in a field, or using a focused control, keeps its own keyboard behaviour. */
export function ownsKeys(target: EventTarget | null | undefined): boolean {
  if (!target || typeof (target as Element).closest !== "function") return false;
  const el = target as HTMLElement;
  if (el.isContentEditable) return true;
  return el.closest("input, textarea, select, button, a[href], summary, [role='button'], [role='slider']") !== null;
}

export function readerShortcut(e: KeyLike, mode: ReaderMode): ReaderAction | null {
  if (e.altKey || e.ctrlKey || e.metaKey) return null;
  if (ownsKeys(e.target)) return null;
  if (e.key === " " || e.key === "Spacebar") return "toggle";
  if (mode !== "rsvp") return null;
  if (e.key === "ArrowRight" || e.key === "ArrowUp") return "faster";
  if (e.key === "ArrowLeft" || e.key === "ArrowDown") return "slower";
  return null;
}

export function nextPace(wpm: number, action: "faster" | "slower", min: number, max: number): number {
  const value = action === "faster" ? wpm + PACE_STEP : wpm - PACE_STEP;
  return Math.min(max, Math.max(min, value));
}
