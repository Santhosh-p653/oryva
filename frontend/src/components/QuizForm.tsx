"use client";

import { useEffect, useRef, useState } from "react";
import type { QuizQuestion } from "@/lib/api";
import type { Language } from "@/lib/settings";

interface Props {
  questions: QuizQuestion[];
  language: Language;
  onSubmit: (answers: Record<string, number>) => void;
  busy?: boolean;
}

/** One question at a time. Native radio buttons, so keyboard, screen readers and voice control work. */
export function QuizForm({ questions, language, onSubmit, busy = false }: Props) {
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [missing, setMissing] = useState(false);
  const legend = useRef<HTMLLegendElement>(null);
  const q = questions[index];
  const last = index === questions.length - 1;
  const chosen = answers[q.id];
  const unreviewed = questions.some((x) => x.review_status !== "reviewed");

  useEffect(() => {
    legend.current?.focus();
  }, [index]);

  const next = () => {
    if (chosen === undefined) {
      setMissing(true);
      return;
    }
    setMissing(false);
    if (last) onSubmit(answers);
    else setIndex(index + 1);
  };

  return (
    <section aria-labelledby="quiz-title">
      <h1 id="quiz-title">Check your understanding</h1>
      <p className="muted" aria-live="polite">
        Question {index + 1} of {questions.length}
      </p>
      {unreviewed ? <p className="hint">These questions are drafts and have not been reviewed yet.</p> : null}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          next();
        }}
        aria-label="Question"
      >
        <fieldset className="quiz" aria-describedby={missing ? "quiz-missing" : undefined}>
          <legend ref={legend} tabIndex={-1} lang={language}>
            {q.prompt}
          </legend>
          {q.options.map((option, i) => (
            <label key={i} className={`option${chosen === i ? " selected" : ""}`} lang={language}>
              <input
                type="radio"
                name={q.id}
                value={i}
                checked={chosen === i}
                onChange={() => {
                  setAnswers((a) => ({ ...a, [q.id]: i }));
                  setMissing(false);
                }}
              />
              <span>{option}</span>
            </label>
          ))}
        </fieldset>
        {missing ? (
          <p id="quiz-missing" className="error" role="alert">
            Choose an answer to continue.
          </p>
        ) : null}

        <div className="actions">
          {index > 0 ? (
            <button type="button" className="btn" onClick={() => setIndex(index - 1)} disabled={busy}>
              Back
            </button>
          ) : null}
          <button type="submit" className="btn primary" disabled={busy}>
            {last ? (busy ? "Checking" : "See my score") : "Next question"}
          </button>
        </div>
      </form>
    </section>
  );
}
