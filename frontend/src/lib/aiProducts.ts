import { ApiError, codeFrom, messageFrom, request } from "./api";
import type { Language } from "./settings";

/** Client for the ADR-008 routes: listening, translation, oral reading, AI-drafted questions and usage. */

export interface ListeningSession {
  id: string;
  passage_id: string;
  language: Language;
  speaker: string;
  model: string;
  pace: number;
  audio_key: string;
  chunks: number;
}

export interface AudioRef {
  audio_key: string;
  chunks: number;
  speaker: string;
  model: string;
}

export interface Translation {
  text: string;
  source_language: Language;
  target_language: Language;
  model: string;
  assisted: boolean;
}

export interface OralReading {
  id: string;
  passage_id: string;
  status: "processing" | "done" | "failed";
  error: string | null;
  audio_seconds: number | null;
  words_total: number | null;
  words_matched: number | null;
  words_skipped: number | null;
  words_substituted: number | null;
  words_inserted: number | null;
  oral_wpm: number | null;
}

export interface GeneratedQuestion {
  id: string;
  prompt: string;
  options: string[];
  review_status: string;
  model: string;
  prompt_version: string;
}

export interface ParsedDocumentResult {
  text: string;
  language: Language;
  language_code: string;
  pages: number;
  cost_inr: number;
  truncated_for_transliterate: boolean;
}

export interface TransliterateResult {
  text: string;
  source_language: Language;
  target_language: Language;
  source_code: string;
  target_code: string;
  characters: number;
  cost_inr: number;
}

export interface SamvaadConfig {
  configured: boolean;
  org_id: string;
  workspace_id: string;
  app_id: string;
  user_identifier: string;
}

export type DubLanguage = Language | "as";

export interface DubbingStartResult {
  job_id: string;
  status: string;
  source_language: DubLanguage;
  target_language: DubLanguage;
  source_code: string;
  target_code: string;
  exports: ("video" | "audio" | "srt")[];
}

export interface DubbingExportItem {
  export_type: string;
  target_language: string;
  status: string;
  download_url: string | null;
}

export interface DubbingStatusResult {
  job_id: string;
  status: string;
  progress: number;
  exports: DubbingExportItem[];
}

export const DOC_MAX_BYTES = 5_000_000;
export const DUB_MAX_BYTES = 25_000_000;
export const DUB_POLL_MS = 5000;
export const TRANSLITERATE_MAX_CHARS = 1000;

/** Sarvam batch jobs are polled every 5 seconds or slower (rate-limit guidance). */
export const ORAL_POLL_MS = 5000;

export const audioUrl = (key: string, index: number) => `/api/audio/${encodeURIComponent(key)}/${index}`;

const id = encodeURIComponent;

export const aiApi = {
  startListening: (passage_id: string, pace: number) =>
    request<ListeningSession>("/api/listening-sessions", { method: "POST", body: JSON.stringify({ passage_id, pace }) }),
  finishListening: (sessionId: string, listened_ms: number) =>
    request<{ id: string }>(`/api/listening-sessions/${id(sessionId)}/finish`, {
      method: "POST",
      body: JSON.stringify({ listened_ms: Math.round(listened_ms) }),
    }),
  listenFeedback: (attemptId: string) => request<AudioRef>(`/api/activities/${id(attemptId)}/listen`, { method: "POST" }),
  translateSentence: (sessionId: string, text: string) =>
    request<Translation>(`/api/reading-sessions/${id(sessionId)}/translate`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  translateFeedback: (attemptId: string) =>
    request<{ parts: string[]; target_language: Language; model: string }>(
      `/api/activities/${id(attemptId)}/translate-feedback`,
      { method: "POST" },
    ),
  oralReading: (readingId: string) => request<OralReading>(`/api/oral-readings/${id(readingId)}`),
  async startOralReading(passageId: string, audio: Blob, durationMs: number): Promise<OralReading> {
    // Raw audio body, like the Dictate route: no form parsing needed on the server.
    const res = await fetch(`/api/passages/${id(passageId)}/oral-readings`, {
      method: "POST",
      body: audio,
      credentials: "same-origin",
      headers: { "Content-Type": audio.type.split(";")[0] || "audio/webm", "X-Audio-Duration-Ms": String(Math.round(durationMs)) },
    });
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      /* no JSON */
    }
    if (!res.ok) throw new ApiError(res.status, messageFrom(body, res.status), codeFrom(body));
    return body as OralReading;
  },
  generatedQuestions: (passageId: string) =>
    request<GeneratedQuestion[]>(`/api/passages/${id(passageId)}/generated-questions`),
  draftQuestions: (passageId: string) =>
    request<{ saved: GeneratedQuestion[]; prism_checked: boolean; used_fallback: boolean }>(
      `/api/passages/${id(passageId)}/generated-questions`,
      { method: "POST", body: JSON.stringify({ count: 3 }) },
    ),
  async parseDocument(file: Blob, language: Language): Promise<ParsedDocumentResult> {
    const contentType = file.type.split(";")[0].trim() || "application/pdf";
    const res = await fetch(`/api/tools/doc-parse?language=${encodeURIComponent(language)}`, {
      method: "POST",
      body: file,
      credentials: "same-origin",
      headers: { "Content-Type": contentType },
    });
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      /* no JSON */
    }
    if (!res.ok) throw new ApiError(res.status, messageFrom(body, res.status), codeFrom(body));
    return body as ParsedDocumentResult;
  },
  transliterate: (text: string, source_language: Language, target_language: Language) =>
    request<TransliterateResult>("/api/tools/transliterate", {
      method: "POST",
      body: JSON.stringify({ text, source_language, target_language }),
    }),
  samvaadConfig: () => request<SamvaadConfig>("/api/sarvam/config"),
  async startDubbing(
    file: Blob,
    source: DubLanguage,
    target: DubLanguage,
    exports: ("video" | "audio" | "srt")[],
  ): Promise<DubbingStartResult> {
    const contentType = file.type.split(";")[0].trim() || "video/mp4";
    const qs = new URLSearchParams({ source, target, exports: exports.join(",") });
    const res = await fetch(`/api/tools/dub?${qs.toString()}`, {
      method: "POST",
      body: file,
      credentials: "same-origin",
      headers: { "Content-Type": contentType },
    });
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      /* no JSON */
    }
    if (!res.ok) throw new ApiError(res.status, messageFrom(body, res.status), codeFrom(body));
    return body as DubbingStartResult;
  },
  dubbingStatus: (jobId: string) => request<DubbingStatusResult>(`/api/tools/dub/${id(jobId)}`),
};
