"use client";

import { useEffect, useRef, useState } from "react";
import { aiApi, ORAL_POLL_MS, type OralReading as OralResult } from "@/lib/aiProducts";
import { api, ApiError, type PassageDetail } from "@/lib/api";
import { previewStyle, type Settings } from "@/lib/settings";

type State =
  | { kind: "idle" }
  | { kind: "recording"; started: number }
  | { kind: "processing"; id: string }
  | { kind: "done"; result: OralResult }
  | { kind: "error"; message: string };

/**
 * Oral reading: the reader reads the whole passage aloud; Saaras transcribes it in a batch job and the server
 * aligns the words. Oral WPM is its own number and never changes silent-reading WPM or the baseline.
 */
export function OralReading({ passageId, settings }: { passageId: string; settings: Settings }) {
  const [passage, setPassage] = useState<PassageDetail | null>(null);
  const [state, setState] = useState<State>({ kind: "idle" });
  const recorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    api.getPassage(passageId).then(setPassage, () => setState({ kind: "error", message: "Could not load the passage." }));
  }, [passageId]);

  useEffect(() => {
    if (state.kind !== "processing") return;
    const timer = window.setInterval(async () => {
      try {
        const r = await aiApi.oralReading(state.id);
        if (r.status === "done") setState({ kind: "done", result: r });
        if (r.status === "failed") setState({ kind: "error", message: "The recording could not be transcribed. Try again." });
      } catch {
        /* keep polling; a later poll may succeed */
      }
    }, ORAL_POLL_MS);
    return () => window.clearInterval(timer);
  }, [state]);

  useEffect(() => {
    if (state.kind === "done") heading.current?.focus();
  }, [state.kind]);

  const canRecord = typeof window !== "undefined" && "MediaRecorder" in window && !!navigator.mediaDevices;

  async function start() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      chunks.current = [];
      rec.ondataavailable = (e) => e.data.size > 0 && chunks.current.push(e.data);
      rec.start();
      recorder.current = rec;
      setState({ kind: "recording", started: performance.now() });
    } catch {
      setState({ kind: "error", message: "The microphone could not be opened. Check the browser permission." });
    }
  }

  async function stop() {
    if (state.kind !== "recording" || !recorder.current) return;
    const durationMs = performance.now() - state.started;
    const rec = recorder.current;
    const stopped = new Promise<void>((resolve) => (rec.onstop = () => resolve()));
    rec.stop();
    rec.stream.getTracks().forEach((t) => t.stop());
    await stopped;
    const blob = new Blob(chunks.current, { type: rec.mimeType || "audio/webm" });
    try {
      const r = await aiApi.startOralReading(passageId, blob, durationMs);
      setState({ kind: "processing", id: r.id });
    } catch (err) {
      setState({ kind: "error", message: err instanceof ApiError ? err.message : "The recording could not be sent." });
    }
  }

  return (
    <main className="card wide">
      <h1>Read aloud</h1>
      <p className="hint" id="oral-notice">
        Your recording is sent to Sarvam (Saaras) to be turned into text. Oryva does not keep the audio. Oral reading
        speed is shown on its own and does not change your reading speed or baseline.
      </p>
      {passage ? (
        <div className="passage" lang={passage.language} style={previewStyle(settings)}>
          {passage.text.split(/\n\s*\n/).map((p, i) => (
            <p key={i}>{p}</p>
          ))}
        </div>
      ) : null}
      <div className="actions">
        {state.kind === "recording" ? (
          <button type="button" className="btn primary" onClick={() => void stop()}>
            Stop and send
          </button>
        ) : (
          <button
            type="button"
            className="btn primary"
            onClick={() => void start()}
            disabled={!canRecord || !passage || state.kind === "processing"}
            aria-describedby="oral-notice"
          >
            Start recording
          </button>
        )}
      </div>
      <p role="status" aria-live="polite">
        {state.kind === "recording" ? "Recording. Read the whole passage, then press Stop and send." : null}
        {state.kind === "processing" ? "Processing your recording. This can take a minute." : null}
        {!canRecord ? "Recording is not available in this browser." : null}
      </p>
      {state.kind === "error" ? (
        <p className="error banner" role="alert">
          {state.message}
        </p>
      ) : null}
      {state.kind === "done" ? (
        <section aria-labelledby="oral-result">
          <h2 id="oral-result" ref={heading} tabIndex={-1}>
            Oral reading result
          </h2>
          <dl className="metrics">
            <div>
              <dt>Oral reading speed</dt>
              <dd>{state.result.oral_wpm} words per minute (words read as written)</dd>
            </div>
            <div>
              <dt>Words read as written</dt>
              <dd>
                {state.result.words_matched} of {state.result.words_total}
              </dd>
            </div>
            <div>
              <dt>Skipped</dt>
              <dd>{state.result.words_skipped}</dd>
            </div>
            <div>
              <dt>Read differently</dt>
              <dd>{state.result.words_substituted}</dd>
            </div>
            <div>
              <dt>Extra words</dt>
              <dd>{state.result.words_inserted}</dd>
            </div>
          </dl>
          <p className="hint">
            Speech recognition can mishear words, so &quot;read differently&quot; may include its mistakes.
          </p>
        </section>
      ) : null}
    </main>
  );
}
