import type { CSSProperties } from "react";

export type Language = "en" | "ta";
export type Goal = "general" | "study" | "work" | "research";
export type FontFamily = "system" | "serif" | "sans" | "mono" | "dyslexia";
export type Orientation = "auto" | "portrait" | "landscape";
export type Theme = "system" | "light" | "dark";
export type Mode = "paragraph" | "rsvp";

export interface Settings {
  language_preference: Language;
  goal: Goal;
  font_family: FontFamily;
  font_size: number;
  line_height: number;
  letter_spacing: number;
  orientation: Orientation;
  theme: Theme;
  default_mode: Mode;
  target_wpm: number;
  onboarding_completed: boolean;
}

export const DEFAULT_SETTINGS: Settings = {
  language_preference: "en",
  goal: "general",
  font_family: "system",
  font_size: 20,
  line_height: 1.7,
  letter_spacing: 0,
  orientation: "auto",
  theme: "system",
  default_mode: "paragraph",
  target_wpm: 200,
  onboarding_completed: false,
};

// Ranges mirror backend/app/schemas.py. The server is the authority.
export const RANGES = {
  font_size: { min: 14, max: 36, step: 1 },
  line_height: { min: 1.2, max: 2.4, step: 0.1 },
  letter_spacing: { min: -0.05, max: 0.3, step: 0.01 },
  target_wpm: { min: 50, max: 1500, step: 10 },
} as const;

// System fonts only. No font files are bundled; Tamil relies on the OS fonts listed here.
export const FONT_STACKS: Record<FontFamily, string> = {
  system: 'system-ui, -apple-system, "Segoe UI", "Noto Sans Tamil", "Nirmala UI", Latha, sans-serif',
  serif: 'Georgia, "Noto Serif Tamil", "Nirmala UI", Latha, serif',
  sans: 'Arial, Helvetica, "Noto Sans Tamil", "Nirmala UI", Latha, sans-serif',
  mono: 'ui-monospace, "Cascadia Mono", Consolas, monospace',
  dyslexia: 'Verdana, "Trebuchet MS", "Noto Sans Tamil", "Nirmala UI", sans-serif',
};

export const FONT_LABELS: Record<FontFamily, string> = {
  system: "System default",
  serif: "Serif",
  sans: "Sans serif",
  mono: "Monospace",
  dyslexia: "High legibility",
};

export const SAMPLE_TEXT: Record<Language, string> = {
  en: "Reading is a skill you can train. Clear spacing and a comfortable size help you focus on meaning.",
  ta: "வாசிப்பு பயிற்சியால் வளரும் திறன். தெளிவான இடைவெளியும் வசதியான எழுத்து அளவும் புரிதலுக்கு உதவும்.",
};

export function previewStyle(s: Pick<Settings, "font_family" | "font_size" | "line_height" | "letter_spacing">): CSSProperties {
  // Tamil needs more line height than Latin text (design guide: at least 1.8).
  return {
    fontFamily: FONT_STACKS[s.font_family],
    fontSize: `${s.font_size}px`,
    lineHeight: s.line_height,
    letterSpacing: `${s.letter_spacing}em`,
  };
}
