import { ApiError, codeFrom, messageFrom, request } from "./api";
import type { Language } from "./settings";

// Types mirror backend/app/active_learning/schemas.py and ai/sarvam/evaluation.py (ADR-007).

export type ActivityKind = "outline" | "analogy" | "recall";
export type Level = "strong" | "adequate" | "partial" | "weak";

export interface ActivityOptions {
  reading_session_id: string;
  passage_id: string;
  passage_title: string;
  language: Language;
  outline_available: boolean;
  key_ideas_review_status: string | null;
  key_ideas_error: string | null;
  concepts: { id: string; text: string }[];
  recall_questions: { id: string; prompt: string }[];
  voice_available: boolean;
  voice_language_code: string | null;
}

export interface Transcription {
  text: string;
  transcript: string;
  degraded: string | null;
  language: string;
  audio_seconds: number;
}

export interface Evaluation {
  kind: ActivityKind;
  language: string;
  overall: { level: Level; model_level: Level; summary: string };
  coverage: { reference_id: string; reference: string; status: "covered" | "partial" | "missing"; note: string }[];
  strengths: { point: string; quote: string }[];
  missing_concepts: { reference_id: string; reference: string; why_it_matters: string }[];
  misconceptions: { reader_claim: string; issue: string; passage_quote: string }[];
  unsupported: { reader_claim: string; note: string }[];
  suggestions: string[];
  structure: { missing_connections: string[] } | null;
  analogy: {
    mapping: { reader_part: string; passage_part: string; relation_holds: boolean; note: string }[];
    breaks_down_at: string[];
  } | null;
  checks: { dropped_ungrounded: number; adjustments: string[] };
  model?: string;
}

export interface Attempt {
  id: string;
  reading_session_id: string;
  kind: ActivityKind;
  question_id: string | null;
  concept_id: string | null;
  concept_text: string | null;
  language: string;
  response_text: string;
  input_method: "text" | "voice";
  raw_transcript: string | null;
  dictate_degraded: string | null;
  revision_of: string | null;
  evaluation_status: "pending" | "ok" | "failed";
  evaluation_error: string | null;
  evaluation_message: string | null;
  evaluation: Evaluation | null;
  created_at: string;
}

export interface ActivityInput {
  kind: ActivityKind;
  text: string;
  input_method: "text" | "voice";
  raw_transcript?: string;
  dictate_degraded?: string;
  concept_id?: string;
  concept_text?: string;
  question_id?: string;
  revision_of?: string;
}

/** Content types the backend accepts for a clip (dictate_client.ALLOWED_AUDIO_TYPES). */
export const AUDIO_TYPES = ["audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg", "audio/aac", "audio/flac"];
export const MAX_ANSWER_CHARS = 4000;

const enc = encodeURIComponent;

export const activitiesApi = {
  options: (sessionId: string) => request<ActivityOptions>(`/api/reading-sessions/${enc(sessionId)}/activities/options`),
  history: (sessionId: string) => request<Attempt[]>(`/api/reading-sessions/${enc(sessionId)}/activities`),
  submit: (sessionId: string, body: ActivityInput) =>
    request<Attempt>(`/api/reading-sessions/${enc(sessionId)}/activities`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  retry: (attemptId: string) => request<Attempt>(`/api/activities/${enc(attemptId)}/evaluate`, { method: "POST" }),

  /** Sends the clip as the raw request body. The server calls Sarvam; the browser never sees a key. */
  async transcribe(sessionId: string, clip: Blob, contentType: string): Promise<Transcription> {
    const res = await fetch(`/api/reading-sessions/${enc(sessionId)}/transcribe`, {
      method: "POST",
      body: clip,
      headers: { "Content-Type": contentType },
      credentials: "same-origin",
    });
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      /* no JSON body */
    }
    if (!res.ok) throw new ApiError(res.status, messageFrom(body, res.status), codeFrom(body));
    return body as Transcription;
  },
};

export const LEVEL_LABELS: Record<Level, string> = {
  strong: "Strong understanding",
  adequate: "Good understanding with gaps",
  partial: "Partial understanding",
  weak: "Needs another look",
};

export const KIND_LABELS: Record<ActivityKind, string> = {
  outline: "Reverse outline",
  analogy: "Analogy",
  recall: "Recall in your own words",
};

export const KEY_IDEAS_ERRORS: Record<string, string> = {
  ai_not_configured: "AI feedback is not set up on this server, so the outline and analogy activities are off.",
  rate_limited: "The AI service is busy. Reload the page in a minute to try again.",
  evaluation_unavailable: "The AI service could not prepare this passage. Reload the page to try again.",
  key_ideas_unavailable: "The passage's key ideas could not be prepared. Reload the page to try again.",
};

/** Maps a recorder MIME type such as "audio/webm;codecs=opus" to one the server accepts, or null. */
export function clipContentType(mime: string): string | null {
  const base = mime.split(";")[0].trim().toLowerCase();
  return AUDIO_TYPES.includes(base) ? base : null;
}

/** Builds the stored outline text from its three parts. Empty parts are left out. */
export function outlineText(central: string, supporting: string, evidence: string): string {
  return [
    ["Central idea", central],
    ["Supporting points", supporting],
    ["Evidence and examples", evidence],
  ]
    .filter(([, value]) => value.trim())
    .map(([label, value]) => `${label}:\n${value.trim()}`)
    .join("\n\n");
}
