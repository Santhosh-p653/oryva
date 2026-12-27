import type { CSSProperties } from "react";

export const LANGUAGES = [
  { code: "en", name: "English", native: "English" },
  { code: "hi", name: "Hindi", native: "हिन्दी" },
  { code: "bn", name: "Bengali", native: "বাংলা" },
  { code: "ta", name: "Tamil", native: "தமிழ்" },
  { code: "te", name: "Telugu", native: "తెలుగు" },
  { code: "kn", name: "Kannada", native: "ಕನ್ನಡ" },
  { code: "ml", name: "Malayalam", native: "മലയാളം" },
  { code: "mr", name: "Marathi", native: "मराठी" },
  { code: "gu", name: "Gujarati", native: "ગુજરાતી" },
  { code: "pa", name: "Punjabi", native: "ਪੰਜਾਬੀ" },
  { code: "or", name: "Odia", native: "ଓଡ଼ିଆ" },
] as const;

export type Language = (typeof LANGUAGES)[number]["code"];

export const LANGUAGE_NAMES = Object.fromEntries(LANGUAGES.map((l) => [l.code, l.name])) as Record<Language, string>;

export function isLanguage(value: string | null | undefined): value is Language {
  return LANGUAGES.some((l) => l.code === value);
}

/** Label for a language picker: native name first, English name in brackets. */
export function languageLabel(l: (typeof LANGUAGES)[number]): string {
  return l.code === "en" ? l.name : `${l.native} (${l.name})`;
}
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
  /** Language that sentence translations and translated feedback go into (Mayura). The server defaults to "en". */
  support_language?: Language;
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

// System fonts only. No font files are bundled. Each stack lists the OS fonts for every supported script,
// so the browser picks the right one per character. "Nirmala UI" covers all of them on Windows.
const INDIC_SANS =
  '"Noto Sans Tamil", "Noto Sans Devanagari", "Noto Sans Bengali", "Noto Sans Telugu", "Noto Sans Kannada", "Noto Sans Malayalam", "Noto Sans Gujarati", "Noto Sans Gurmukhi", "Noto Sans Oriya", "Nirmala UI", Latha';
const INDIC_SERIF =
  '"Noto Serif Tamil", "Noto Serif Devanagari", "Noto Serif Bengali", "Noto Serif Telugu", "Noto Serif Kannada", "Noto Serif Malayalam", "Noto Serif Gujarati", "Noto Serif Gurmukhi", "Noto Sans Oriya", "Nirmala UI", Latha';

export const FONT_STACKS: Record<FontFamily, string> = {
  system: `system-ui, -apple-system, "Segoe UI", ${INDIC_SANS}, sans-serif`,
  serif: `Georgia, ${INDIC_SERIF}, serif`,
  sans: `Arial, Helvetica, ${INDIC_SANS}, sans-serif`,
  mono: 'ui-monospace, "Cascadia Mono", Consolas, monospace',
  dyslexia: `Verdana, "Trebuchet MS", ${INDIC_SANS}, sans-serif`,
};

export const FONT_LABELS: Record<FontFamily, string> = {
  system: "System default",
  serif: "Serif",
  sans: "Sans serif",
  mono: "Monospace",
  dyslexia: "High legibility",
};

// Short preview sentences. Not reviewed by a native reader, except English and Tamil.
export const SAMPLE_TEXT: Record<Language, string> = {
  en: "Reading is a skill you can train. Clear spacing and a comfortable size help you focus on meaning.",
  hi: "पढ़ना एक ऐसा कौशल है जिसका अभ्यास किया जा सकता है। साफ़ दूरी और आरामदायक आकार अर्थ पर ध्यान देने में मदद करते हैं।",
  bn: "পড়া একটি দক্ষতা যা অনুশীলনে বাড়ে। পরিষ্কার ফাঁক ও আরামদায়ক আকার অর্থের দিকে মন দিতে সাহায্য করে।",
  ta: "வாசிப்பு பயிற்சியால் வளரும் திறன். தெளிவான இடைவெளியும் வசதியான எழுத்து அளவும் புரிதலுக்கு உதவும்.",
  te: "చదవడం అభ్యాసంతో పెరిగే నైపుణ్యం. స్పష్టమైన ఖాళీ, సౌకర్యవంతమైన పరిమాణం అర్థంపై దృష్టి పెట్టడానికి సహాయపడతాయి.",
  kn: "ಓದುವುದು ಅಭ್ಯಾಸದಿಂದ ಬೆಳೆಯುವ ಕೌಶಲ. ಸ್ಪಷ್ಟವಾದ ಅಂತರ ಮತ್ತು ಆರಾಮದಾಯಕ ಗಾತ್ರ ಅರ್ಥದ ಮೇಲೆ ಗಮನ ಇಡಲು ನೆರವಾಗುತ್ತವೆ.",
  ml: "വായന പരിശീലനത്തിലൂടെ വളരുന്ന ഒരു കഴിവാണ്. വ്യക്തമായ അകലവും സൗകര്യപ്രദമായ വലിപ്പവും അർത്ഥത്തിൽ ശ്രദ്ധിക്കാൻ സഹായിക്കും.",
  mr: "वाचन हे सरावाने वाढणारे कौशल्य आहे. स्पष्ट अंतर आणि सोयीचा आकार अर्थावर लक्ष ठेवण्यास मदत करतात.",
  gu: "વાંચન એ અભ્યાસથી વધતી કુશળતા છે. સ્પષ્ટ અંતર અને અનુકૂળ કદ અર્થ પર ધ્યાન આપવામાં મદદ કરે છે.",
  pa: "ਪੜ੍ਹਨਾ ਅਭਿਆਸ ਨਾਲ ਵਧਣ ਵਾਲਾ ਹੁਨਰ ਹੈ। ਸਾਫ਼ ਵਿੱਥ ਅਤੇ ਆਰਾਮਦਾਇਕ ਆਕਾਰ ਅਰਥ ਉੱਤੇ ਧਿਆਨ ਦੇਣ ਵਿੱਚ ਮਦਦ ਕਰਦੇ ਹਨ।",
  or: "ପଢ଼ିବା ଅଭ୍ୟାସରେ ବଢ଼ୁଥିବା ଏକ କୌଶଳ। ସ୍ପଷ୍ଟ ବ୍ୟବଧାନ ଓ ଆରାମଦାୟକ ଆକାର ଅର୍ଥ ଉପରେ ଧ୍ୟାନ ଦେବାରେ ସାହାଯ୍ୟ କରେ।",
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
