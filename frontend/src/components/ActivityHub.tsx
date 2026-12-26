"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/api";
import {
  activitiesApi,
  KEY_IDEAS_ERRORS,
  KIND_LABELS,
  LEVEL_LABELS,
  MAX_ANSWER_CHARS,
  outlineText,
  type ActivityInput,
  type ActivityKind,
  type ActivityOptions,
  type Attempt,
} from "@/lib/activities";
import { EvaluationView } from "./EvaluationView";
import { VoiceInput, type VoiceMeta } from "./VoiceInput";

const OWN_CONCEPT = "__own__";

type Load = { phase: "loading" } | { phase: "error"; message: string } | { phase: "ready"; options: ActivityOptions };

interface Draft {
  central: string;
  supporting: string;
  evidence: string;
  answer: string;
  conceptChoice: string;
  ownConcept: string;
  questionId: string;
  revisionOf: string | null;
}

const EMPTY: Draft = {
  central: "",
  supporting: "",
  evidence: "",
  answer: "",
  conceptChoice: "",
  ownConcept: "",
  questionId: "",
  revisionOf: null,
};

/** Phase 5: reverse outline, analogy and recall after a finished reading, with optional voice input. */
export function ActivityHub({ sessionId }: { sessionId: string }) {
  const [load, setLoad] = useState<Load>({ phase: "loading" });
  const [history, setHistory] = useState<Attempt[]>([]);
  const [kind, setKind] = useState<ActivityKind | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [voice, setVoice] = useState<VoiceMeta[]>([]);
  const [current, setCurrent] = useState<Attempt | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [announce, setAnnounce] = useState("");
  const stepHeading = useRef<HTMLHeadingElement>(null);
  const feedbackHeading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [options, past] = await Promise.all([activitiesApi.options(sessionId), activitiesApi.history(sessionId)]);
        if (cancelled) return;
        setLoad({ phase: "ready", options });
        setHistory(past);
      } catch (err) {
        if (!cancelled)
          setLoad({ phase: "error", message: err instanceof ApiError ? err.message : "The activities could not be loaded." });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [sessionId]);

  useEffect(() => {
    if (kind && !current) stepHeading.current?.focus();
  }, [kind, current]);

  useEffect(() => {
    if (current) feedbackHeading.current?.focus();
  }, [current]);

  if (load.phase === "loading") return <p role="status">Loading activities</p>;
  if (load.phase === "error")
    return (
      <section className="card narrow" aria-labelledby="activities-error">
        <h1 id="activities-error">Activities are not available</h1>
        <p role="alert">{load.message}</p>
        <Link href="/read" className="btn">
          Choose a passage
        </Link>
      </section>
    );

  const options = load.options;
  const lang = options.language;
  const set = (patch: Partial<Draft>) => setDraft((d) => ({ ...d, ...patch }));
  const onVoice = (meta: VoiceMeta) => setVoice((v) => [...v, meta]);
  const keyIdeasNote = options.key_ideas_error ? KEY_IDEAS_ERRORS[options.key_ideas_error] ?? KEY_IDEAS_ERRORS.key_ideas_unavailable : null;

  const choose = (next: ActivityKind) => {
    setKind(next);
    setDraft(EMPTY);
    setVoice([]);
    setCurrent(null);
    setFormError("");
  };

  const buildInput = (): ActivityInput | string => {
    if (!kind) return "Choose an activity.";
    const text = kind === "outline" ? outlineText(draft.central, draft.supporting, draft.evidence) : draft.answer.trim();
    if (!text) return "Write or say your answer before submitting.";
    if (text.length > MAX_ANSWER_CHARS) return `Keep your answer under ${MAX_ANSWER_CHARS} characters.`;
    const input: ActivityInput = { kind, text, input_method: voice.length ? "voice" : "text" };
    if (voice.length) {
      input.raw_transcript = voice.map((v) => v.transcript).join("\n").slice(0, 2 * MAX_ANSWER_CHARS);
      const degraded = voice.find((v) => v.degraded)?.degraded;
      if (degraded) input.dictate_degraded = degraded;
    }
    if (kind === "analogy") {
      if (!draft.conceptChoice) return "Choose a concept, or write your own.";
      if (draft.conceptChoice === OWN_CONCEPT) {
        if (!draft.ownConcept.trim()) return "Write the concept you want to explain.";
        input.concept_text = draft.ownConcept.trim();
      } else input.concept_id = draft.conceptChoice;
    }
    if (kind === "recall") {
      if (!draft.questionId) return "Choose a question to answer.";
      input.question_id = draft.questionId;
    }
    if (draft.revisionOf) input.revision_of = draft.revisionOf;
    return input;
  };

  const submit = async () => {
    const input = buildInput();
    if (typeof input === "string") {
      setFormError(input);
      return;
    }
    setFormError("");
    setBusy(true);
    setAnnounce("Getting feedback on your answer");
    try {
      const attempt = await activitiesApi.submit(sessionId, input);
      setHistory((h) => [attempt, ...h]);
      setCurrent(attempt);
      setAnnounce(attempt.evaluation_status === "ok" ? "Feedback is ready" : "Your answer is saved, but feedback failed");
    } catch (err) {
      setAnnounce("");
      setFormError(err instanceof ApiError ? err.message : "Your answer could not be sent. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const retry = async () => {
    if (!current) return;
    setBusy(true);
    setAnnounce("Asking for feedback again");
    try {
      const attempt = await activitiesApi.retry(current.id);
      setHistory((h) => h.map((a) => (a.id === attempt.id ? attempt : a)));
      setCurrent(attempt);
      setAnnounce(attempt.evaluation_status === "ok" ? "Feedback is ready" : "Feedback failed again. Your answer is still saved");
    } catch (err) {
      setAnnounce(err instanceof ApiError ? err.message : "Feedback could not be requested.");
    } finally {
      setBusy(false);
    }
  };

  const revise = () => {
    if (!current) return;
    const original = current;
    // Start from the original wording. The original stays stored unchanged; the revision is a new answer.
    setDraft({
      ...EMPTY,
      central: original.kind === "outline" ? original.response_text : "",
      answer: original.kind === "outline" ? "" : original.response_text,
      conceptChoice: original.concept_id ?? (original.concept_text ? OWN_CONCEPT : ""),
      ownConcept: original.concept_id ? "" : original.concept_text ?? "",
      questionId: original.question_id ?? "",
      revisionOf: original.id,
    });
    setVoice([]);
    setCurrent(null);
  };

  // The answer on screen is not repeated in the list below it.
  const earlier = history.filter((a) => a.id !== current?.id);
  const outlineOff = !options.outline_available;
  const analogyOff = options.concepts.length === 0;
  const recallOff = options.recall_questions.length === 0;

  return (
    <section aria-labelledby="activities-title" className="activities">
      <h1 id="activities-title">Active learning</h1>
      <p>
        <span>Passage: </span>
        <span lang={lang}>{options.passage_title}</span>
      </p>
      <p className="hint">
        Rebuild, explain or recall what you read, in your own words. Type, or speak and then correct the text.
        Feedback comes from AI and is checked against the passage. It never changes your quiz score or Effective WPM.
      </p>
      {options.key_ideas_review_status === "UNREVIEWED" ? (
        <p className="hint">The passage&apos;s key ideas were drafted by AI and have not been reviewed by a person yet.</p>
      ) : null}
      {keyIdeasNote ? <p role="status">{keyIdeasNote}</p> : null}

      <fieldset className="activity-choice">
        <legend>Choose an activity</legend>
        {(
          [
            ["outline", "Rebuild the passage's structure: its central idea, supporting points and evidence.", outlineOff],
            ["analogy", "Explain one idea from the passage with an analogy of your own.", analogyOff],
            ["recall", "Answer a question from memory, without options.", recallOff],
          ] as [ActivityKind, string, boolean][]
        ).map(([value, description, off]) => (
          <label key={value} className={`option${kind === value ? " selected" : ""}`}>
            <input
              type="radio"
              name="activity"
              value={value}
              checked={kind === value}
              disabled={off || busy}
              onChange={() => choose(value)}
              aria-describedby={`activity-${value}-desc`}
            />
            <span>{KIND_LABELS[value]}</span>
            <span id={`activity-${value}-desc`} className="hint">
              {off ? " Not available for this passage right now." : ` ${description}`}
            </span>
          </label>
        ))}
      </fieldset>

      <p className="visually-hidden" role="status" aria-live="polite">
        {announce}
      </p>

      {kind && !current ? (
        <form
          aria-labelledby="step-title"
          onSubmit={(e) => {
            e.preventDefault();
            void submit();
          }}
        >
          <h2 id="step-title" ref={stepHeading} tabIndex={-1}>
            {KIND_LABELS[kind]}
            {draft.revisionOf ? ": revise your answer" : ""}
          </h2>

          {kind === "outline" ? (
            <>
              <p className="hint">Write from memory. The passage&apos;s own outline is only shown after you submit.</p>
              <VoiceInput
                id="outline-central"
                label="Central idea"
                hint="In one or two sentences, what is the passage mainly saying?"
                value={draft.central}
                onChange={(v) => set({ central: v })}
                onVoice={onVoice}
                lang={lang}
                sessionId={sessionId}
                voiceAvailable={options.voice_available}
                rows={3}
                disabled={busy}
              />
              <VoiceInput
                id="outline-supporting"
                label="Supporting points"
                hint="The main points that back up the central idea, one per line, in order."
                value={draft.supporting}
                onChange={(v) => set({ supporting: v })}
                onVoice={onVoice}
                lang={lang}
                sessionId={sessionId}
                voiceAvailable={options.voice_available}
                disabled={busy}
              />
              <VoiceInput
                id="outline-evidence"
                label="Evidence and examples"
                hint="Events, examples or details the passage uses to show its points."
                value={draft.evidence}
                onChange={(v) => set({ evidence: v })}
                onVoice={onVoice}
                lang={lang}
                sessionId={sessionId}
                voiceAvailable={options.voice_available}
                rows={4}
                disabled={busy}
              />
            </>
          ) : null}

          {kind === "analogy" ? (
            <>
              <fieldset>
                <legend>Which idea will you explain?</legend>
                {options.concepts.map((c) => (
                  <label key={c.id} className={`option${draft.conceptChoice === c.id ? " selected" : ""}`}>
                    <input
                      type="radio"
                      name="concept"
                      value={c.id}
                      checked={draft.conceptChoice === c.id}
                      onChange={() => set({ conceptChoice: c.id })}
                      disabled={busy}
                    />
                    <span lang={lang}>{c.text}</span>
                  </label>
                ))}
                <label className={`option${draft.conceptChoice === OWN_CONCEPT ? " selected" : ""}`}>
                  <input
                    type="radio"
                    name="concept"
                    value={OWN_CONCEPT}
                    checked={draft.conceptChoice === OWN_CONCEPT}
                    onChange={() => set({ conceptChoice: OWN_CONCEPT })}
                    disabled={busy}
                  />
                  <span>An idea of my own</span>
                </label>
              </fieldset>
              {draft.conceptChoice === OWN_CONCEPT ? (
                <div className="field">
                  <label htmlFor="own-concept">The idea from the passage you want to explain</label>
                  <input
                    id="own-concept"
                    type="text"
                    value={draft.ownConcept}
                    maxLength={300}
                    lang={lang}
                    onChange={(e) => set({ ownConcept: e.target.value })}
                    disabled={busy}
                  />
                </div>
              ) : null}
              <VoiceInput
                id="analogy-answer"
                label="Your analogy"
                hint="Compare the idea to something familiar, and say which part stands for which. Feedback checks whether the relations really match, not whether it sounds similar."
                value={draft.answer}
                onChange={(v) => set({ answer: v })}
                onVoice={onVoice}
                lang={lang}
                sessionId={sessionId}
                voiceAvailable={options.voice_available}
                disabled={busy}
              />
            </>
          ) : null}

          {kind === "recall" ? (
            <>
              <fieldset>
                <legend>Choose a question</legend>
                {options.recall_questions.map((q) => (
                  <label key={q.id} className={`option${draft.questionId === q.id ? " selected" : ""}`}>
                    <input
                      type="radio"
                      name="question"
                      value={q.id}
                      checked={draft.questionId === q.id}
                      onChange={() => set({ questionId: q.id })}
                      disabled={busy || !!draft.revisionOf}
                    />
                    <span lang={lang}>{q.prompt}</span>
                  </label>
                ))}
              </fieldset>
              <VoiceInput
                id="recall-answer"
                label="Your answer"
                hint="Answer from memory, in your own words."
                value={draft.answer}
                onChange={(v) => set({ answer: v })}
                onVoice={onVoice}
                lang={lang}
                sessionId={sessionId}
                voiceAvailable={options.voice_available}
                rows={4}
                disabled={busy}
              />
            </>
          ) : null}

          {formError ? (
            <p className="error" role="alert">
              {formError}
            </p>
          ) : null}
          <div className="actions">
            <button type="submit" className="btn primary" disabled={busy}>
              {busy ? "Getting feedback" : "Submit for feedback"}
            </button>
          </div>
        </form>
      ) : null}

      {current ? (
        <EvaluationView
          ref={feedbackHeading}
          attempt={current}
          busy={busy}
          onRetry={current.evaluation_status === "ok" ? undefined : () => void retry()}
          onRevise={revise}
        />
      ) : null}

      {earlier.length ? (
        <section aria-labelledby="history-title" className="activity-history">
          <h2 id="history-title">Your earlier answers</h2>
          <ul>
            {earlier.map((a) => (
              <li key={a.id}>
                <details>
                  <summary>
                    {KIND_LABELS[a.kind]}
                    {a.revision_of ? " (revision)" : ""}:{" "}
                    {a.evaluation_status === "ok" && a.evaluation
                      ? LEVEL_LABELS[a.evaluation.overall.level]
                      : "no feedback yet"}
                  </summary>
                  <EvaluationView attempt={a} variant="history" />
                </details>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      <div className="actions">
        <Link href="/dashboard" className="btn">
          Dashboard
        </Link>
        <Link href="/read" className="btn">
          Choose another passage
        </Link>
      </div>
    </section>
  );
}
