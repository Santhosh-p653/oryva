"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  api,
  ApiError,
  type PassageDetail,
  type Purpose,
  type QuizQuestion,
  type QuizResult,
  type ReadingResult,
} from "@/lib/api";
import { MIN_ACTIVE_MS } from "@/lib/reading";
import type { Mode, Settings } from "@/lib/settings";
import dynamic from "next/dynamic";
import { FocusBar } from "./FocusBar";
import { useFocusMode } from "./FocusMode";
import { GeneratedQuestions } from "./GeneratedQuestions";
import { ParagraphReader } from "./ParagraphReader";
import { TranslatePanel } from "./TranslatePanel";
import { QuizForm } from "./QuizForm";
import { QuizResultCard } from "./QuizResultCard";
import { ReadingResultCard } from "./ReadingResultCard";
import { SectionSkeleton } from "./Skeleton";

// Loaded only when needed: RSVP only in one-word mode, listening only on the result screen.
const RsvpReader = dynamic(() => import("./RsvpReader").then((m) => m.RsvpReader), {
  loading: () => <SectionSkeleton label="Loading reader" lines={3} />,
});
const PassageListen = dynamic(() => import("./ListenControl").then((m) => m.PassageListen));

type Phase =
  | { kind: "loading" }
  | { kind: "reading"; sessionId: string }
  | { kind: "quiz"; reading: ReadingResult }
  | { kind: "result"; result: ReadingResult }
  | { kind: "quizResult"; result: QuizResult };

interface Props {
  passageId: string;
  mode: Mode;
  settings: Settings;
  purpose?: Purpose;
}

export function ReadingSession({ passageId, mode, settings, purpose = "practice" }: Props) {
  const [passage, setPassage] = useState<PassageDetail | null>(null);
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [phase, setPhase] = useState<Phase>({ kind: "loading" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const resultHeading = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    setPhase({ kind: "loading" });
    setError(null);
    (async () => {
      try {
        const [p, qs] = await Promise.all([api.getPassage(passageId), api.getQuestions(passageId)]);
        const s = await api.startReading(passageId, mode, purpose);
        if (cancelled) return;
        setPassage(p);
        setQuestions(qs);
        setPhase({ kind: "reading", sessionId: s.id });
      } catch (err) {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Could not load the passage.");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [passageId, mode, purpose, attempt]);

  useEffect(() => {
    if (phase.kind === "result" || phase.kind === "quizResult") {
      resultHeading.current?.querySelector<HTMLElement>("h1")?.focus();
    }
  }, [phase]);

  async function finish(sessionId: string, activeMs: number, wordsShown?: number) {
    if (activeMs < MIN_ACTIVE_MS) {
      setError("That was under a second. Read a little longer before finishing.");
      return;
    }
    setError(null);
    try {
      const reading = await api.finishReading(sessionId, activeMs, mode === "rsvp" ? wordsShown : undefined);
      setPhase(questions.length > 0 ? { kind: "quiz", reading } : { kind: "result", result: reading });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the result. Try again.");
    }
  }

  async function submit(sessionId: string, answers: Record<string, number>) {
    setBusy(true);
    setError(null);
    try {
      setPhase({ kind: "quizResult", result: await api.submitQuiz(sessionId, answers) });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not check your answers. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const again = () => setAttempt((n) => n + 1);

  // Focus mode: the app frame is hidden while the passage is on screen.
  const reading = phase.kind === "reading" && passage !== null;
  useFocusMode(reading);
  const [rsvpProgress, setRsvpProgress] = useState<{ value: number; max: number } | undefined>(undefined);
  const onRsvpProgress = useCallback((value: number, max: number) => setRsvpProgress({ value, max }), []);

  return (
    <main className={`card wide${reading ? " reading-focus" : ""}`}>
      {reading && passage ? (
        <FocusBar title={passage.title} lang={passage.language} mode={mode} progress={rsvpProgress} />
      ) : null}
      {purpose === "calibration" && (phase.kind === "reading" || phase.kind === "quiz") ? (
        <p className="badge">Calibration reading: read at your normal pace.</p>
      ) : null}
      {error ? (
        <p className="error banner" role="alert">
          {error}
        </p>
      ) : null}
      {phase.kind === "loading" && !error ? <SectionSkeleton label="Loading passage" lines={5} /> : null}
      {phase.kind === "reading" && passage ? (
        mode === "rsvp" ? (
          <RsvpReader
            key={phase.sessionId}
            passage={passage}
            settings={settings}
            onDone={(ms, shown) => void finish(phase.sessionId, ms, shown)}
            onProgress={onRsvpProgress}
          />
        ) : (
          <>
            <ParagraphReader
              key={phase.sessionId}
              passage={passage}
              settings={settings}
              onDone={(ms) => void finish(phase.sessionId, ms)}
            />
            {passage.language !== (settings.support_language ?? "en") ? (
              <TranslatePanel sessionId={phase.sessionId} />
            ) : null}
          </>
        )
      ) : null}
      {phase.kind === "quiz" && passage ? (
        <QuizForm
          questions={questions}
          language={passage.language}
          busy={busy}
          onSubmit={(answers) => void submit(phase.reading.id, answers)}
        />
      ) : null}
      {phase.kind === "result" ? (
        <div ref={resultHeading}>
          <ReadingResultCard result={phase.result} onAgain={again} />
        </div>
      ) : null}
      {phase.kind === "quizResult" && passage ? (
        <div ref={resultHeading}>
          <QuizResultCard result={phase.result} questions={questions} title={passage.title} onAgain={again} />
        </div>
      ) : null}
      {passage && (phase.kind === "result" || phase.kind === "quizResult") ? (
        <>
          <PassageListen passageId={passage.id} />
          <GeneratedQuestions passageId={passage.id} language={passage.language} />
        </>
      ) : null}
      {passage ? (
        <p className="hint source">
          Source: {passage.source_title}, {passage.source_author}.{" "}
          <a href={passage.source_url} target="_blank" rel="noreferrer">
            Internet Archive
          </a>
          . {passage.license}
        </p>
      ) : null}
    </main>
  );
}
