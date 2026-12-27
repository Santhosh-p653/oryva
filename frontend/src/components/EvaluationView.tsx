"use client";

import { forwardRef, useState } from "react";
import { KIND_LABELS, LEVEL_LABELS, type Attempt } from "@/lib/activities";
import { aiApi } from "@/lib/aiProducts";
import { ApiError } from "@/lib/api";
import { ListenControl } from "./ListenControl";

/** Listen to the feedback (Bulbul) and show it in the reader's support language (Mayura). */
function FeedbackTools({ attemptId }: { attemptId: string }) {
  const [translated, setTranslated] = useState<{ parts: string[]; lang: string } | null>(null);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  async function translate() {
    setBusy(true);
    setStatus("Translating feedback");
    try {
      const r = await aiApi.translateFeedback(attemptId);
      setTranslated({ parts: r.parts, lang: r.target_language });
      setStatus("Feedback translated. This reading is now marked assisted.");
    } catch (err) {
      setStatus(err instanceof ApiError ? err.message : "Translation is not available right now.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="feedback-tools">
      <ListenControl label="Listen to the feedback" load={() => aiApi.listenFeedback(attemptId)} />
      <div className="actions">
        <button type="button" className="btn" onClick={() => void translate()} disabled={busy}>
          Show feedback in my language
        </button>
      </div>
      <p className="hint" role="status" aria-live="polite">
        {status}
      </p>
      {translated ? (
        <div lang={translated.lang} className="translation">
          {translated.parts.map((p, i) => (
            <p key={i}>{p}</p>
          ))}
        </div>
      ) : null}
    </div>
  );
}

interface Props {
  attempt: Attempt;
  onRetry?: () => void;
  onRevise?: () => void;
  busy?: boolean;
  /** "history" renders a quieter copy for the earlier-answers list: h3 heading, own ids, no live alert. */
  variant?: "current" | "history";
}

const COVERAGE_LABELS = { covered: "Covered", partial: "Partly covered", missing: "Missing" } as const;

/**
 * Structured AI feedback next to the reader's original answer. There is no score: the level is a category,
 * and every strength and misconception was checked to quote the passage (ADR-007).
 */
export const EvaluationView = forwardRef<HTMLHeadingElement, Props>(function EvaluationView(
  { attempt, onRetry, onRevise, busy = false, variant = "current" },
  headingRef,
) {
  const ev = attempt.evaluation;
  const lang = attempt.language;
  const history = variant === "history";
  const headingId = `${history ? "history" : "feedback"}-${attempt.id}`;
  const Heading = history ? "h3" : "h2";
  const Sub = history ? "h4" : "h3";

  return (
    <section aria-labelledby={headingId} className="feedback">
      <Heading id={headingId} ref={headingRef} tabIndex={-1}>
        Feedback: {KIND_LABELS[attempt.kind]}
      </Heading>

      <div className="feedback-original">
        <Sub>Your answer{attempt.input_method === "voice" ? " (spoken, then checked by you)" : ""}</Sub>
        {attempt.concept_text ? (
          <p>
            Concept: <span lang={lang}>{attempt.concept_text}</span>
          </p>
        ) : null}
        <p className="original-text" lang={lang}>
          {attempt.response_text}
        </p>
      </div>

      {attempt.evaluation_status !== "ok" || !ev ? (
        <div role={history ? undefined : "alert"} className="feedback-failed">
          <p>{attempt.evaluation_message ?? "Feedback is not ready yet. Your answer is saved."}</p>
          {onRetry ? (
            <button type="button" className="btn primary" onClick={onRetry} disabled={busy}>
              {busy ? "Asking for feedback" : "Try getting feedback again"}
            </button>
          ) : null}
        </div>
      ) : (
        <>
          <p className="level" data-testid="feedback-level">
            <strong>{LEVEL_LABELS[ev.overall.level]}</strong>
          </p>
          <p lang={lang}>{ev.overall.summary}</p>

          {ev.strengths.length ? (
            <>
              <Sub>What you understood</Sub>
              <ul>
                {ev.strengths.map((s, i) => (
                  <li key={i}>
                    <span lang={lang}>{s.point}</span>
                    <blockquote lang={lang}>{s.quote}</blockquote>
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {ev.coverage.length ? (
            <>
              <Sub>Key ideas from the passage</Sub>
              <ul className="coverage">
                {ev.coverage.map((c) => (
                  <li key={c.reference_id}>
                    <span className={`tag ${c.status}`}>{COVERAGE_LABELS[c.status]}</span>{" "}
                    <span lang={lang}>{c.reference}</span>
                    {c.note ? (
                      <span className="muted" lang={lang}>
                        {" "}
                        {c.note}
                      </span>
                    ) : null}
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {ev.missing_concepts.length ? (
            <>
              <Sub>Missing ideas</Sub>
              <ul>
                {ev.missing_concepts.map((m, i) => (
                  <li key={i} lang={lang}>
                    <strong>{m.reference}</strong> {m.why_it_matters}
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {ev.structure?.missing_connections.length ? (
            <>
              <Sub>Missing connections</Sub>
              <ul>
                {ev.structure.missing_connections.map((c, i) => (
                  <li key={i} lang={lang}>
                    {c}
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {ev.misconceptions.length ? (
            <>
              <Sub>Misunderstandings</Sub>
              <ul>
                {ev.misconceptions.map((m, i) => (
                  <li key={i}>
                    <span>You wrote: </span>
                    <q lang={lang}>{m.reader_claim}</q>
                    <span lang={lang}> {m.issue}</span>
                    <blockquote lang={lang}>{m.passage_quote}</blockquote>
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {ev.unsupported.length ? (
            <>
              <Sub>Not in the passage</Sub>
              <ul>
                {ev.unsupported.map((u, i) => (
                  <li key={i}>
                    <q lang={lang}>{u.reader_claim}</q> <span lang={lang}>{u.note}</span>
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {ev.analogy ? (
            <>
              <Sub>How your analogy maps to the passage</Sub>
              <table className="mapping">
                <caption className="hint">Each part of your analogy and what it stands for in the passage.</caption>
                <thead>
                  <tr>
                    <th scope="col">Your analogy</th>
                    <th scope="col">In the passage</th>
                    <th scope="col">Does the relation hold?</th>
                  </tr>
                </thead>
                <tbody>
                  {ev.analogy.mapping.map((m, i) => (
                    <tr key={i}>
                      <td lang={lang}>{m.reader_part}</td>
                      <td lang={lang}>{m.passage_part}</td>
                      <td>
                        {m.relation_holds ? "Yes" : "No"}
                        {m.note ? (
                          <span className="muted" lang={lang}>
                            {" "}
                            {m.note}
                          </span>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {ev.analogy.breaks_down_at.length ? (
                <>
                  <Sub>Where the analogy breaks down</Sub>
                  <ul>
                    {ev.analogy.breaks_down_at.map((b, i) => (
                      <li key={i} lang={lang}>
                        {b}
                      </li>
                    ))}
                  </ul>
                </>
              ) : null}
            </>
          ) : null}

          <Sub>What to try next</Sub>
          <ol>
            {ev.suggestions.map((s, i) => (
              <li key={i} lang={lang}>
                {s}
              </li>
            ))}
          </ol>

          <p className="hint">
            AI feedback from Sarvam, checked so that every quote comes from the passage or your answer.
            {ev.checks.dropped_ungrounded > 0
              ? ` ${ev.checks.dropped_ungrounded} point(s) were removed because they did not quote the text correctly.`
              : ""}
            {ev.overall.level !== ev.overall.model_level
              ? " The level was lowered because of the problems listed above."
              : ""}{" "}
            It can still be wrong; trust the passage.
          </p>
          {!history ? <FeedbackTools attemptId={attempt.id} /> : null}
        </>
      )}

      {onRevise ? (
        <div className="actions">
          <button type="button" className="btn" onClick={onRevise} disabled={busy}>
            Revise my answer
          </button>
        </div>
      ) : null}
    </section>
  );
});
