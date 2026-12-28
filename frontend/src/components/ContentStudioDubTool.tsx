"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/api";
import {
  aiApi,
  DUB_MAX_BYTES,
  DUB_POLL_MS,
  type DubbingExportItem,
  type DubbingStartResult,
  type DubLanguage,
} from "@/lib/aiProducts";
import { LANGUAGES, languageLabel, type Settings } from "@/lib/settings";

const ACCEPTED_MEDIA = "video/mp4,video/webm,audio/mpeg,audio/wav,audio/mp4";
const DUB_LANGUAGES: { code: DubLanguage; label: string }[] = [
  ...LANGUAGES.map((l) => ({ code: l.code as DubLanguage, label: languageLabel(l) })),
  { code: "as", label: "Assamese (অসমীয়া)" },
];
const TERMINAL_STATES = new Set(["completed", "failed", "partial_failure", "deleted"]);

export function ContentStudioDubTool({ settings }: { settings: Settings }) {
  const defaultSource: DubLanguage = settings.language_preference || "en";
  const defaultTarget: DubLanguage = defaultSource === "ta" ? "en" : "ta";

  const [file, setFile] = useState<File | null>(null);
  const [sourceLang, setSourceLang] = useState<DubLanguage>(defaultSource);
  const [targetLang, setTargetLang] = useState<DubLanguage>(defaultTarget);
  const [wantVideo, setWantVideo] = useState(true);
  const [wantAudio, setWantAudio] = useState(false);
  const [wantSrt, setWantSrt] = useState(true);
  const [job, setJob] = useState<DubbingStartResult | null>(null);
  const [jobState, setJobState] = useState("");
  const [progress, setProgress] = useState(0);
  const [exports, setExports] = useState<DubbingExportItem[]>([]);
  const [status, setStatus] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const resultHeadingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (!job || TERMINAL_STATES.has(jobState)) return;
    let cancelled = false;
    const timer = window.setInterval(async () => {
      try {
        const res = await aiApi.dubbingStatus(job.job_id);
        if (cancelled) return;
        setJobState(res.status);
        setProgress(res.progress);
        if (res.status === "completed") {
          setExports(res.exports);
          setStatus("Dubbing complete. Downloads are ready.");
          queueMicrotask(() => resultHeadingRef.current?.focus());
        } else if (TERMINAL_STATES.has(res.status)) {
          setError(`Dubbing job ended with status: ${res.status}.`);
          setStatus("");
        } else {
          setStatus(`Dubbing status: ${res.status} (${res.progress}%).`);
        }
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : "Could not check dubbing status.");
      }
    }, DUB_POLL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [job, jobState]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setExports([]);
    setJob(null);
    setJobState("");
    setProgress(0);

    if (!file) {
      setError("Choose an MP4, WebM, MP3, WAV or M4A file first.");
      return;
    }
    if (file.size === 0) {
      setError("The selected file is empty.");
      return;
    }
    if (file.size > DUB_MAX_BYTES) {
      setError("Choose a file smaller than 25 MB.");
      return;
    }
    if (sourceLang === targetLang) {
      setError("Choose two different languages for dubbing.");
      return;
    }
    const selected: ("video" | "audio" | "srt")[] = [];
    if (wantVideo) selected.push("video");
    if (wantAudio) selected.push("audio");
    if (wantSrt) selected.push("srt");
    if (selected.length === 0) {
      setError("Select at least one export format (video, audio or SRT).");
      return;
    }

    setSubmitting(true);
    setStatus("Starting Sarvam Content Studio dubbing job…");
    try {
      const started = await aiApi.startDubbing(file, sourceLang, targetLang, selected);
      setJob(started);
      setJobState(started.status);
      setStatus(`Job ${started.job_id} queued (${started.source_code} → ${started.target_code}).`);
      queueMicrotask(() => resultHeadingRef.current?.focus());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start dubbing.");
      setStatus("");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="card" aria-labelledby="dub-tool-heading">
      <h2 id="dub-tool-heading">4. Dub media (Sarvam Content Studio)</h2>
      <p className="muted">
        Upload a short video or audio clip (max 25 MB) to dub it into another Indian language with voice cloning
        via Sarvam Content Studio. Estimated cost: ₹40/min per target language. Files are not stored on Oryva.
      </p>

      <div aria-live="polite" role="status" className="muted">
        {status}
      </div>
      {error && (
        <p role="alert" className="error-text">
          {error}
        </p>
      )}

      <form onSubmit={handleSubmit} className="stack">
        <div className="field">
          <label htmlFor="dub-file">Video or audio file (MP4, WebM, MP3, WAV or M4A, max 25 MB)</label>
          <input
            id="dub-file"
            type="file"
            accept={ACCEPTED_MEDIA}
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </div>
        <div className="field">
          <label htmlFor="dub-source-lang">Source language</label>
          <select
            id="dub-source-lang"
            value={sourceLang}
            onChange={(e) => setSourceLang(e.target.value as DubLanguage)}
          >
            {DUB_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="dub-target-lang">Target language</label>
          <select
            id="dub-target-lang"
            value={targetLang}
            onChange={(e) => setTargetLang(e.target.value as DubLanguage)}
          >
            {DUB_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
        </div>
        <fieldset className="stack">
          <legend>Exports</legend>
          <label>
            <input type="checkbox" checked={wantVideo} onChange={(e) => setWantVideo(e.target.checked)} /> Video (MP4)
          </label>
          <label>
            <input type="checkbox" checked={wantAudio} onChange={(e) => setWantAudio(e.target.checked)} /> Audio
          </label>
          <label>
            <input type="checkbox" checked={wantSrt} onChange={(e) => setWantSrt(e.target.checked)} /> Subtitles (SRT)
          </label>
        </fieldset>
        <div>
          <button type="submit" className="btn primary" disabled={submitting}>
            {submitting ? "Starting…" : "Start dubbing"}
          </button>
        </div>
      </form>

      {job && (
        <div style={{ marginTop: "1rem" }}>
          <h3 ref={resultHeadingRef} tabIndex={-1}>
            Dubbing job: {job.job_id}
          </h3>
          <p className="muted">
            Status: {jobState || job.status} · Progress: {progress}% · {job.source_code} → {job.target_code}
          </p>
          {exports.length > 0 && (
            <ul>
              {exports.map((item, i) => (
                <li key={`${item.target_language}-${item.export_type}-${i}`}>
                  {item.download_url ? (
                    <a href={item.download_url} target="_blank" rel="noopener noreferrer">
                      Download {item.export_type.toUpperCase()} ({item.target_language})
                    </a>
                  ) : (
                    <span>
                      {item.export_type.toUpperCase()} ({item.target_language}): {item.status}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
