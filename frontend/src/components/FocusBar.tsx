"use client";

import { X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

interface Props {
  title: string;
  lang: string;
  mode: "paragraph" | "rsvp";
  /** Words shown so far (RSVP). Paragraph mode uses the scroll position instead. */
  progress?: { value: number; max: number };
  exitHref?: string;
}

/** How far the page is scrolled, 0 to 1. A short passage that fits on screen counts as fully in view. */
export function scrollFraction(scrollY: number, viewport: number, total: number): number {
  if (total <= viewport) return 1;
  return Math.min(1, Math.max(0, (scrollY + viewport) / total));
}

function useScrollProgress(enabled: boolean): number {
  const [value, setValue] = useState(0);
  useEffect(() => {
    if (!enabled) return;
    const update = () =>
      setValue(scrollFraction(window.scrollY, window.innerHeight, document.documentElement.scrollHeight));
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, [enabled]);
  return value;
}

/** Thin bar shown in focus mode: passage title, progress, shortcut hint and a way out. */
export function FocusBar({ title, lang, mode, progress, exitHref = "/read" }: Props) {
  const scrolled = useScrollProgress(mode === "paragraph");
  const value = mode === "rsvp" && progress ? progress.value : Math.round(scrolled * 100);
  const max = mode === "rsvp" && progress ? progress.max : 100;
  const label = mode === "rsvp" ? "Words shown" : "Position in the page";

  return (
    <div className="focus-bar" role="region" aria-label="Reading controls">
      <div className="focus-bar-inner">
        <p className="focus-title" lang={lang}>
          {title}
        </p>
        <p className="shortcut-hint" id="shortcut-hint">
          <span className="visually-hidden">Keyboard shortcuts: </span>
          <kbd>Space</kbd> {mode === "rsvp" ? "play or pause" : "start, pause or resume"}
          {mode === "rsvp" ? (
            <>
              {" · "}
              <kbd aria-label="Left arrow">←</kbd> <kbd aria-label="Right arrow">→</kbd> pace (while paused)
            </>
          ) : null}
        </p>
        <Link href={exitHref} className="btn ghost focus-exit">
          <X size={20} strokeWidth={1.75} aria-hidden="true" />
          <span>Exit reading</span>
        </Link>
      </div>
      <progress className="focus-progress" max={max} value={value} aria-label={label} />
    </div>
  );
}
