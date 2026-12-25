"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ActiveTimer, formatDuration, rsvpIntervalMs } from "@/lib/reading";
import { previewStyle, RANGES, type Settings } from "@/lib/settings";
import type { PassageDetail } from "@/lib/api";

interface Props {
  passage: PassageDetail;
  settings: Settings;
  onDone: (activeMs: number, wordsShown: number) => void;
  timer?: ActiveTimer;
}

/**
 * One word at a time at a fixed pace. The pace slider changes speed only for this reading;
 * the saved target WPM is never changed here.
 */
export function RsvpReader({ passage, settings, onDone, timer: injected }: Props) {
  const timer = useRef(injected ?? new ActiveTimer()).current;
  const total = passage.words.length;
  const [index, setIndex] = useState(0); // words shown so far
  const [running, setRunning] = useState(false);
  const [wpm, setWpm] = useState(settings.target_wpm);
  const finished = useRef(false);

  const finish = useCallback(
    (shown: number) => {
      if (finished.current) return;
      finished.current = true;
      timer.pause();
      setRunning(false);
      onDone(timer.elapsedMs(), Math.max(shown, 1));
    },
    [onDone, timer],
  );

  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setIndex((i) => Math.min(i + 1, total)), rsvpIntervalMs(wpm));
    return () => window.clearInterval(id);
  }, [running, wpm, total]);

  // Give the last word its full display time, then finish.
  useEffect(() => {
    if (!running || index < total) return;
    const id = window.setTimeout(() => finish(total), rsvpIntervalMs(wpm));
    return () => window.clearTimeout(id);
  }, [running, index, total, wpm, finish]);

  useEffect(() => {
    const onVisibility = () => {
      if (document.hidden && timer.running) {
        timer.pause();
        setRunning(false);
      }
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, [timer]);

  const toggle = () => {
    if (timer.running) {
      timer.pause();
      setRunning(false);
    } else {
      if (index === 0) setIndex(1); // show the first word immediately
      timer.start();
      setRunning(true);
    }
  };

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === " " && e.target === e.currentTarget) {
      e.preventDefault();
      toggle();
    }
  };

  const current = index > 0 ? passage.words[index - 1] : "";

  return (
    <section aria-labelledby="passage-title" onKeyDown={onKey} tabIndex={-1}>
      <h1 id="passage-title">{passage.title}</h1>
      <p className="muted" role="status" aria-live="polite">
        {running ? "Playing" : index === 0 ? "Press Play to start." : "Paused"}. Word {index} of {total}.
      </p>

      <div className="rsvp" lang={passage.language} style={previewStyle(settings)}>
        {/* The changing word is hidden from screen readers; reading it aloud every interval would be unusable. */}
        <span data-testid="rsvp-word" aria-hidden="true">
          {current || "\u00a0"}
        </span>
      </div>

      <progress max={total} value={index} aria-label="Words shown" />

      <div className="field">
        <label htmlFor="rsvp-wpm">
          Pace for this reading: <output htmlFor="rsvp-wpm">{wpm} WPM</output>
        </label>
        <input
          id="rsvp-wpm"
          type="range"
          min={RANGES.target_wpm.min}
          max={Math.min(RANGES.target_wpm.max, 1000)}
          step={RANGES.target_wpm.step}
          value={wpm}
          disabled={running}
          onChange={(e) => setWpm(Number(e.target.value))}
        />
        <p className="hint">Change the pace while paused. Your saved target stays {settings.target_wpm} WPM.</p>
      </div>

      <div className="actions">
        <span className="muted">{formatDuration(timer.elapsedMs())}</span>
        <button type="button" className="btn" onClick={toggle} disabled={index >= total}>
          {running ? "Pause" : index === 0 ? "Play" : "Resume"}
        </button>
        <button type="button" className="btn primary" onClick={() => finish(index)} disabled={index === 0}>
          Stop and see result
        </button>
      </div>
    </section>
  );
}
