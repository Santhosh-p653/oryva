import { ArrowRight, Brain, Gauge, Lightbulb, Zap } from "lucide-react";
import Link from "next/link";
import type { QuizQuestion, QuizResult } from "@/lib/api";
import { LANGUAGE_NAMES } from "@/lib/settings";

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

function signed(value: number): string {
  return `${value > 0 ? "+" : ""}${value}%`;
}

interface Props {
  result: QuizResult;
  questions: QuizQuestion[];
  title: string;
  onAgain: () => void;
}

export function QuizResultCard({ result, questions, title, onAgain }: Props) {
  const byId = new Map(questions.map((q) => [q.id, q]));
  const cal = result.calibration;
  const change = result.change_vs_baseline_percent;

  return (
    <section aria-labelledby="result-title" className="result">
      <h1 id="result-title" tabIndex={-1}>
        {cal ? "Calibration reading done" : "Your result"}
      </h1>
      <p className="muted">{title}</p>

      <dl className="metrics">
        <div className="metric">
          <dt>
            <Gauge size={24} strokeWidth={1.75} aria-hidden="true" /> Speed
          </dt>
          <dd>{Math.round(result.wpm)} WPM</dd>
        </div>
        <div className="metric">
          <dt>
            <Brain size={24} strokeWidth={1.75} aria-hidden="true" /> Comprehension
          </dt>
          <dd data-testid="result-accuracy">
            {percent(result.accuracy)} ({result.correct} of {result.total})
          </dd>
        </div>
        <div className="metric">
          <dt>
            <Zap size={24} strokeWidth={1.75} aria-hidden="true" /> Effective WPM
          </dt>
          <dd data-testid="result-effective">{Math.round(result.effective_wpm)}</dd>
        </div>
      </dl>
      <p className="hint">Effective WPM is your speed multiplied by the share of questions you got right.</p>
      {result.wpm > 1000 ? (
        <p className="badge" role="note" data-testid="result-too-fast">
          Unusually fast (over 1,000 WPM). It looks like you clicked through quickly — re-read at your normal pace for
          an accurate baseline.
        </p>
      ) : null}
      {result.assisted ? (
        <p className="badge" data-testid="result-assisted">
          Assisted reading: you used translation, so this result is not compared with or used for your baseline.
        </p>
      ) : null}

      {change !== null && result.baseline ? (
        <p data-testid="result-change">
          {signed(change)} against your baseline of {Math.round(result.baseline.effective_wpm)} Effective WPM.{" "}
          <span className="hint">Early result: with only a few passages, you may have read this one before.</span>
        </p>
      ) : null}
      {change === null && result.baseline && !cal && result.mode === "rsvp" ? (
        <p className="hint">
          One-word-at-a-time results are not compared with your baseline, because you set the pace yourself.
        </p>
      ) : null}

      {cal ? (
        <div className="calibration-status" role="status">
          {cal.baseline ? (
            <p>
              Your {LANGUAGE_NAMES[cal.language]} baseline is set:{" "}
              <strong>{Math.round(cal.baseline.effective_wpm)} Effective WPM</strong> ({Math.round(cal.baseline.wpm)}{" "}
              WPM, {percent(cal.baseline.accuracy)} comprehension).
            </p>
          ) : (
            <p>
              Calibration: {cal.done} of {cal.needed} passages done.
            </p>
          )}
        </div>
      ) : null}

      <div className="next-action">
        {cal && !cal.baseline && cal.next_passage_id ? (
          <Link
            href={`/read/${encodeURIComponent(cal.next_passage_id)}?mode=paragraph&purpose=calibration`}
            className="btn primary"
          >
            <span>Next calibration passage</span>
            <ArrowRight size={20} strokeWidth={1.75} aria-hidden="true" />
          </Link>
        ) : (
          <Link href={`/activities/${encodeURIComponent(result.reading_session_id)}`} className="btn primary">
            <Lightbulb size={20} strokeWidth={1.75} aria-hidden="true" />
            <span>Go deeper: outline, analogy, recall</span>
          </Link>
        )}
      </div>

      <h2>Answers</h2>
      <ol className="review">
        {result.review.map((r) => {
          const q = byId.get(r.question_id);
          if (!q) return null;
          return (
            <li key={r.question_id} lang={result.language}>
              <span className="review-prompt">{q.prompt}</span>
              <span className={r.correct ? "ok" : "error"} lang="en">
                {r.correct ? "Correct" : "Not quite"}
              </span>
              <span>
                <span lang="en">Answer: </span>
                {q.options[r.answer_index]}
              </span>
              {!r.correct ? (
                <span className="muted">
                  <span lang="en">You chose: </span>
                  {q.options[r.chosen_index]}
                </span>
              ) : null}
            </li>
          );
        })}
      </ol>

      {cal && !cal.baseline && cal.next_passage_id ? null : (
        <div className="actions secondary-actions">
          <Link href="/read" className="btn">
            Choose another passage
          </Link>
          {!cal ? (
            <button type="button" className="btn" onClick={onAgain}>
              Read again
            </button>
          ) : null}
          <Link href="/dashboard" className="btn ghost">
            Dashboard
          </Link>
        </div>
      )}
    </section>
  );
}
