"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/api";
import { activitiesApi, clipContentType, MAX_ANSWER_CHARS } from "@/lib/activities";

/** Under Dictate's 30-second clip limit, with room for encoder delay. */
export const MAX_RECORDING_SECONDS = 28;

export interface VoiceMeta {
  transcript: string;
  degraded: string | null;
}

interface Props {
  id: string;
  label: string;
  hint?: string;
  value: string;
  onChange: (value: string) => void;
  /** Called after each successful transcription, with Dictate's raw transcript. */
  onVoice?: (meta: VoiceMeta) => void;
  lang: string;
  sessionId: string;
  voiceAvailable: boolean;
  rows?: number;
  disabled?: boolean;
}

type Phase = "idle" | "starting" | "recording" | "transcribing";

const DEGRADED_NOTE = "The text was not tidied up, so check it carefully.";

function recordingSupported(): boolean {
  return (
    typeof window !== "undefined" &&
    typeof window.MediaRecorder !== "undefined" &&
    !!navigator.mediaDevices?.getUserMedia
  );
}

function micErrorMessage(err: unknown): string {
  const name = (err as { name?: string } | null)?.name;
  if (name === "NotAllowedError" || name === "SecurityError")
    return "Microphone access was blocked. You can type your answer, or allow the microphone in your browser settings and try again.";
  if (name === "NotFoundError" || name === "OverconstrainedError")
    return "No microphone was found. You can type your answer instead.";
  if (name === "NotReadableError") return "The microphone is in use by another app. Close it and try again, or type.";
  return "Recording could not start. You can type your answer instead.";
}

function transcribeErrorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.code === "audio_too_large") return "The recording was too long. Keep it under 30 seconds.";
    if (err.code === "rate_limited") return "Voice input is busy. Wait a moment and try again, or type.";
    if (err.code === "ai_not_configured") return "Voice input is not set up on this server. Please type your answer.";
    return `${err.message}`;
  }
  return "The recording could not be turned into text. Try again or type your answer.";
}

/**
 * A labelled text box that always works, plus an optional Record button.
 * Speech is turned into text on our server (Sarvam Dictate) and put into the box for the reader to check
 * and correct. Nothing is submitted from here.
 */
export function VoiceInput({
  id,
  label,
  hint,
  value,
  onChange,
  onVoice,
  lang,
  sessionId,
  voiceAvailable,
  rows = 5,
  disabled = false,
}: Props) {
  const [phase, setPhase] = useState<Phase>("idle");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [secondsLeft, setSecondsLeft] = useState(MAX_RECORDING_SECONDS);
  const [supported, setSupported] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const valueRef = useRef(value);
  valueRef.current = value;

  useEffect(() => setSupported(recordingSupported()), []);

  const cleanup = () => {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
  };
  useEffect(() => cleanup, []);

  const stop = () => {
    if (recorder.current && recorder.current.state !== "inactive") recorder.current.stop();
  };

  const send = async (blob: Blob, mime: string) => {
    const type = clipContentType(mime || blob.type);
    if (!type) {
      setPhase("idle");
      setError("This browser records in a format we cannot use. Please type your answer.");
      return;
    }
    if (blob.size === 0) {
      setPhase("idle");
      setError("Nothing was recorded. Try again, or type your answer.");
      return;
    }
    setPhase("transcribing");
    setStatus("Turning your speech into text");
    try {
      const result = await activitiesApi.transcribe(sessionId, blob, type);
      if (!result.text.trim()) {
        setStatus("");
        setError("No speech was heard. Try again closer to the microphone, or type.");
        return;
      }
      const current = valueRef.current;
      const joined = current.trim() ? `${current.trimEnd()} ${result.text}` : result.text;
      onChange(joined.slice(0, MAX_ANSWER_CHARS));
      onVoice?.({ transcript: result.transcript, degraded: result.degraded });
      setStatus(
        `Your speech was added to ${label}. Check and correct it before you submit.${result.degraded ? ` ${DEGRADED_NOTE}` : ""}`,
      );
    } catch (err) {
      setStatus("");
      setError(transcribeErrorMessage(err));
    } finally {
      setPhase("idle");
    }
  };

  const start = async () => {
    setError("");
    setStatus("");
    setPhase("starting");
    let media: MediaStream;
    try {
      media = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      setPhase("idle");
      setError(micErrorMessage(err));
      return;
    }
    let rec: MediaRecorder;
    try {
      rec = new MediaRecorder(media);
    } catch {
      media.getTracks().forEach((t) => t.stop());
      setPhase("idle");
      setError("Recording could not start. You can type your answer instead.");
      return;
    }
    stream.current = media;
    recorder.current = rec;
    const chunks: Blob[] = [];
    rec.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) chunks.push(e.data);
    };
    rec.onerror = () => {
      cleanup();
      setPhase("idle");
      setError("Recording stopped because of an error. Try again, or type your answer.");
    };
    rec.onstop = () => {
      cleanup();
      const mime = rec.mimeType || chunks[0]?.type || "";
      void send(new Blob(chunks, { type: mime }), mime);
    };
    rec.start();
    setSecondsLeft(MAX_RECORDING_SECONDS);
    setPhase("recording");
    setStatus(`Recording. Speak now. It stops by itself after ${MAX_RECORDING_SECONDS} seconds.`);
    let left = MAX_RECORDING_SECONDS;
    timer.current = setInterval(() => {
      left -= 1;
      setSecondsLeft(left);
      if (left <= 0) stop();
    }, 1000);
  };

  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const voiceHintId = `${id}-voice-hint`;
  const describedBy = [hint ? hintId : null, error ? errorId : null].filter(Boolean).join(" ") || undefined;
  const voiceOn = voiceAvailable && supported;
  const busy = phase !== "idle";

  return (
    <div className="voice-input">
      <label htmlFor={id}>{label}</label>
      {hint ? (
        <p id={hintId} className="hint">
          {hint}
        </p>
      ) : null}
      <textarea
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        rows={rows}
        maxLength={MAX_ANSWER_CHARS}
        lang={lang}
        aria-describedby={describedBy}
        disabled={disabled || phase === "transcribing"}
      />
      <div className="voice-controls">
        {phase === "recording" ? (
          <button type="button" className="btn" onClick={stop}>
            Stop recording ({secondsLeft} s left)
          </button>
        ) : (
          <button
            type="button"
            className="btn"
            onClick={() => void start()}
            disabled={!voiceOn || busy || disabled}
            aria-describedby={voiceOn ? undefined : voiceHintId}
          >
            {phase === "transcribing" ? "Turning speech into text" : phase === "starting" ? "Starting microphone" : `Speak your answer for ${label}`}
          </button>
        )}
        {!voiceOn ? (
          <span id={voiceHintId} className="hint">
            {voiceAvailable
              ? "Voice input needs a browser with microphone recording. You can type instead."
              : "Voice input is not available for this language. Please type."}
          </span>
        ) : null}
      </div>
      <p className="voice-status" role="status" aria-live="polite">
        {status}
      </p>
      {error ? (
        <p id={errorId} className="error" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
