import type { Language, Mode, Settings } from "./settings";

export interface PassageSummary {
  id: string;
  language: Language;
  title: string;
  word_count: number;
  review_status: "reviewed" | "UNREVIEWED";
}

export interface PassageDetail extends PassageSummary {
  text: string;
  words: string[];
  letter_count: number | null;
  source_title: string;
  source_author: string;
  source_url: string;
  license: string;
}

export interface ReadingResult {
  id: string;
  passage_id: string;
  passage_title: string;
  language: Language;
  mode: Mode;
  started_at: string;
  finished_at: string | null;
  active_ms: number | null;
  words_read: number | null;
  word_count: number;
  wpm: number | null;
  wpm_is_estimate: boolean;
  purpose: Purpose;
  assisted?: boolean;
}

export type Purpose = "practice" | "calibration";

export interface QuizQuestion {
  id: string;
  prompt: string;
  options: string[];
  review_status: "reviewed" | "draft" | "UNREVIEWED";
}

export interface Baseline {
  language: Language;
  wpm: number;
  accuracy: number;
  effective_wpm: number;
  passages_used: number;
  calibrated_at: string;
}

export interface CalibrationProgress {
  language: Language;
  needed: number;
  done: number;
  next_passage_id: string | null;
  baseline: Baseline | null;
}

export interface DailyNewsItem {
  id: string;
  title: string;
  summary: string;
  section: string;
  source: string;
  url: string;
  published_at: string;
  day_label: "Today" | "Yesterday";
  vocabulary: string[];
  word_count: number;
}

export interface DailyNewsResponse {
  updated_at: string;
  window_hours: number;
  sections: string[];
  failed_feeds: number;
  items: DailyNewsItem[];
}

export interface AnalyticsPoint {
  id: string;
  title: string;
  language: Language;
  finished_at: string;
  wpm: number;
  ema_wpm: number | null;
  accuracy: number | null;
  effective_wpm: number | null;
  is_outlier: boolean;
}

export interface AnalyticsInsights {
  total_sessions: number;
  total_words_read: number;
  total_active_minutes: number;
  outliers_flagged: number;
  trend_slope_wpm: number;
  trend_r2: number;
  predicted_next_wpm: number | null;
  smoothed_latest_wpm: number | null;
  mean_accuracy: number | null;
  best_effective_wpm: number | null;
  recommendation: string;
  series: AnalyticsPoint[];
}

export interface QuizResult {
  reading_session_id: string;
  purpose: Purpose;
  mode: Mode;
  language: Language;
  correct: number;
  total: number;
  accuracy: number;
  wpm: number;
  wpm_is_estimate: boolean;
  effective_wpm: number;
  review: { question_id: string; chosen_index: number; answer_index: number; correct: boolean }[];
  baseline: Baseline | null;
  change_vs_baseline_percent: number | null;
  calibration: CalibrationProgress | null;
  /** Translation was used during this reading, so it is not compared with or used for the baseline. */
  assisted?: boolean;
}

export class ApiError extends Error {
  // `code` is the machine-readable code from `{"error": {"code"}}` when the server sends one (Phase 5 routes).
  constructor(public status: number, message: string, public code?: string) {
    super(message);
  }
}

export interface User {
  id: string;
  email: string;
}

// The session lives in an HttpOnly cookie. Nothing secret is kept in JavaScript or local storage.
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { ...(init.headers as Record<string, string>) };
  if (init.body) headers["Content-Type"] = "application/json";
  const res = await fetch(path, { ...init, headers, credentials: "same-origin" });
  if (res.status === 204) return undefined as T;
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    /* no JSON body */
  }
  if (!res.ok) throw new ApiError(res.status, messageFrom(body, res.status), codeFrom(body));
  return body as T;
}

export function codeFrom(body: unknown): string | undefined {
  const code = (body as { error?: { code?: unknown } } | null)?.error?.code;
  return typeof code === "string" ? code : undefined;
}

export function messageFrom(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: string };
    if (first?.msg) return first.msg.replace(/^Value error, /, "");
  }
  return status >= 500 ? "Something went wrong. Please try again." : "The request was not accepted.";
}

export const api = {
  register: (email: string, password: string) =>
    request<User>("/api/auth/register", { method: "POST", body: JSON.stringify({ email, password }) }),
  login: (email: string, password: string) =>
    request<User>("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  logout: () => request<void>("/api/auth/logout", { method: "POST" }),
  deleteAccount: (password: string) =>
    request<void>("/api/auth/me", { method: "DELETE", body: JSON.stringify({ password }) }),
  me: () => request<User>("/api/auth/me"),
  getSettings: () => request<Settings>("/api/settings"),
  saveSettings: (s: Settings) => request<Settings>("/api/settings", { method: "PUT", body: JSON.stringify(s) }),
  resetSettings: () => request<Settings>("/api/settings/reset", { method: "POST" }),
  listPassages: (language?: Language) =>
    request<PassageSummary[]>(language ? `/api/passages?language=${encodeURIComponent(language)}` : "/api/passages"),
  getPassage: (id: string) => request<PassageDetail>(`/api/passages/${encodeURIComponent(id)}`),
  startReading: (passage_id: string, mode: Mode, purpose: Purpose = "practice") =>
    request<ReadingResult>("/api/reading-sessions", {
      method: "POST",
      body: JSON.stringify({ passage_id, mode, purpose }),
    }),
  finishReading: (id: string, active_ms: number, words_read?: number) =>
    request<ReadingResult>(`/api/reading-sessions/${encodeURIComponent(id)}/finish`, {
      method: "POST",
      body: JSON.stringify(words_read === undefined ? { active_ms } : { active_ms, words_read }),
    }),
  readingHistory: () => request<ReadingResult[]>("/api/reading-sessions"),
  getQuestions: (passageId: string) =>
    request<QuizQuestion[]>(`/api/passages/${encodeURIComponent(passageId)}/questions`),
  submitQuiz: (sessionId: string, answers: Record<string, number>) =>
    request<QuizResult>(`/api/reading-sessions/${encodeURIComponent(sessionId)}/quiz`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    }),
  baselines: () => request<Baseline[]>("/api/baselines"),
  calibration: (language: Language) =>
    request<CalibrationProgress>(`/api/calibration/${encodeURIComponent(language)}`),
  dailyNews: (section?: string) =>
    request<DailyNewsResponse>(
      section && section !== "All" ? `/api/news/daily?section=${encodeURIComponent(section)}` : "/api/news/daily",
    ),
  analyticsInsights: (language?: Language) =>
    request<AnalyticsInsights>(
      language ? `/api/analytics/insights?language=${encodeURIComponent(language)}` : "/api/analytics/insights",
    ),
};
