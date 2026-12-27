"use client";

import { useEffect, useRef, useState } from "react";
import { ActiveTimer, formatDuration } from "@/lib/reading";
import { readerShortcut } from "@/lib/shortcuts";
import { previewStyle, type Settings } from "@/lib/settings";
import type { PassageDetail } from "@/lib/api";

interface Props {
  passage: PassageDetail;
  settings: Settings;
  onDone: (activeMs: number) => void;
  timer?: ActiveTimer;
}

/** Whole passage on screen. Time pauses on Pause and when the tab is hidden. */
export function ParagraphReader({ passage, settings, onDone, timer: injected }: Props) {
  const timer = useRef(injected ?? new ActiveTimer()).current;
  const [running, setRunning] = useState(false);
  const [shownMs, setShownMs] = useState(0);
  const [showTimer, setShowTimer] = useState(false);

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

  useEffect(() => {
    if (!running || !showTimer) return;
    const id = window.setInterval(() => setShownMs(timer.elapsedMs()), 500);
    return () => window.clearInterval(id);
  }, [running, showTimer, timer]);

  const toggle = () => {
    if (timer.running) timer.pause();
    else timer.start();
    setRunning(timer.running);
    setShownMs(timer.elapsedMs());
  };

  // Space starts, pauses and resumes, unless a control or text field has focus (lib/shortcuts.ts).
  const toggleRef = useRef(toggle);
  toggleRef.current = toggle;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (readerShortcut(e, "paragraph") !== "toggle") return;
      e.preventDefault();
      toggleRef.current();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  const finish = () => {
    timer.pause();
    setRunning(false);
    onDone(timer.elapsedMs());
  };

  const started = running || timer.elapsedMs() > 0;

  return (
    <section aria-labelledby="passage-title">
      <h1 id="passage-title">{passage.title}</h1>
      <p className="muted" role="status" aria-live="polite">
        {running ? "Reading. Time is running." : started ? "Paused. Time is stopped." : "Press Start when you are ready."}
        {showTimer ? ` ${formatDuration(shownMs)}` : ""}
      </p>

      <div
        className={`passage${started && !running ? " paused" : ""}`}
        lang={passage.language}
        data-testid="passage-text"
        style={previewStyle(settings)}
        aria-hidden={!started}
      >
        {started ? (
          passage.text.split(/\n\s*\n/).map((para, i) => <p key={i}>{para}</p>)
        ) : (
          <p className="muted">The passage appears when you press Start, so the timer measures only reading.</p>
        )}
      </div>

      <div className="actions">
        <label className="inline">
          <input type="checkbox" checked={showTimer} onChange={(e) => setShowTimer(e.target.checked)} /> Show timer
        </label>
        <button type="button" className="btn" onClick={toggle}>
          {running ? "Pause" : started ? "Resume" : "Start"}
        </button>
        <button type="button" className="btn primary" onClick={finish} disabled={!started}>
          I finished reading
        </button>
      </div>
    </section>
  );
}
