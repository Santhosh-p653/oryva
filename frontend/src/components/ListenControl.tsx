"use client";

import { useEffect, useRef, useState } from "react";
import { aiApi, audioUrl } from "@/lib/aiProducts";
import { ApiError } from "@/lib/api";

interface Props {
  /** Starts a listening session or fetches feedback audio; returns where the audio chunks are. */
  load: () => Promise<{ audio_key: string; chunks: number; sessionId?: string }>;
  label: string;
}

/**
 * Plays text-to-speech audio (Bulbul) with Play, Pause and a pace slider. Pace uses the browser's playback rate,
 * so one cached recording serves every pace. Listening is its own session type and never counts as reading.
 */
export function ListenControl({ load, label }: Props) {
  const audio = useRef<HTMLAudioElement>(null);
  const [source, setSource] = useState<{ audio_key: string; chunks: number; sessionId?: string } | null>(null);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [pace, setPace] = useState(1);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const listenedMs = useRef(0);
  const startedAt = useRef<number | null>(null);

  useEffect(() => {
    if (audio.current) audio.current.playbackRate = pace;
  }, [pace, index, source]);

  function stopClock() {
    if (startedAt.current !== null) {
      listenedMs.current += performance.now() - startedAt.current;
      startedAt.current = null;
    }
  }

  // Start playback once <audio> is mounted for the current chunk, and only while playing is true, so a
  // Pause always wins. Pace is left out of the dependencies: changing it must not restart playback; the
  // effect above already applies it.
  useEffect(() => {
    const el = audio.current;
    if (!playing || !el) return;
    el.playbackRate = pace;
    const failed = () => {
      stopClock();
      setPlaying(false);
      setStatus("Press Play to start the audio.");
    };
    let started: Promise<void> | undefined;
    try {
      started = el.play();
    } catch {
      failed();
      return;
    }
    void started?.catch(failed);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, source, index]);

  async function play() {
    setStatus("");
    let current = source;
    if (!current) {
      setBusy(true);
      setStatus("Preparing audio");
      try {
        current = await load();
        setSource(current);
      } catch (err) {
        setStatus(err instanceof ApiError ? err.message : "Audio is not available right now.");
        return;
      } finally {
        setBusy(false);
      }
    }
    setPlaying(true);
    startedAt.current = performance.now();
    setStatus("Playing");
  }

  function pause() {
    audio.current?.pause();
    stopClock();
    setPlaying(false);
    setStatus("Paused");
  }

  function ended() {
    if (source && index + 1 < source.chunks) {
      setIndex(index + 1); // playing stays true, so the effect above plays the next chunk
      return;
    }
    stopClock();
    setPlaying(false);
    setIndex(0);
    setStatus("Finished");
    if (source?.sessionId) void aiApi.finishListening(source.sessionId, listenedMs.current).catch(() => undefined);
  }

  const paceId = `pace-${label.replace(/\W+/g, "-").toLowerCase()}`;
  return (
    <div className="listen" role="group" aria-label={label}>
      <div className="actions">
        {playing ? (
          <button type="button" className="btn" onClick={pause}>
            Pause
          </button>
        ) : (
          <button type="button" className="btn" onClick={() => void play()} disabled={busy}>
            {busy ? "Preparing audio" : label}
          </button>
        )}
      </div>
      <div className="field">
        <label htmlFor={paceId}>Listening pace: {pace.toFixed(1)}×</label>
        <input
          id={paceId}
          type="range"
          min={0.5}
          max={2}
          step={0.1}
          value={pace}
          onChange={(e) => setPace(Number(e.target.value))}
        />
      </div>
      {source ? (
        <audio ref={audio} src={audioUrl(source.audio_key, index)} onEnded={ended} preload="auto" />
      ) : null}
      <p className="hint" role="status" aria-live="polite">
        {status}
      </p>
      <p className="hint">Read aloud by Sarvam Bulbul. Listening does not count as reading speed.</p>
    </div>
  );
}

export function PassageListen({ passageId, pace = 1 }: { passageId: string; pace?: number }) {
  return (
    <ListenControl
      label="Listen to this passage"
      load={async () => {
        const s = await aiApi.startListening(passageId, pace);
        return { audio_key: s.audio_key, chunks: s.chunks, sessionId: s.id };
      }}
    />
  );
}
