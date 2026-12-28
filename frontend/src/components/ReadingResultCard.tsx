import { Clock, FileText, Gauge, Lightbulb } from "lucide-react";
import Link from "next/link";
import type { ReadingResult } from "@/lib/api";
import { formatDuration } from "@/lib/reading";

/** Result of a reading without a quiz (the passage has no questions). Next action: the activities. */
export function ReadingResultCard({ result, onAgain }: { result: ReadingResult; onAgain: () => void }) {
  return (
    <section aria-labelledby="result-title" className="result">
      <h1 id="result-title" tabIndex={-1}>
        Reading result
      </h1>
      <p className="muted">{result.passage_title}</p>
      <dl className="metrics">
        <div className="metric">
          <dt>
            <Gauge size={24} strokeWidth={1.75} aria-hidden="true" /> Speed
          </dt>
          <dd data-testid="result-wpm">
            {result.wpm !== null ? `${Math.round(result.wpm)} WPM` : "Not available"}
          </dd>
        </div>
        <div className="metric">
          <dt>
            <FileText size={24} strokeWidth={1.75} aria-hidden="true" /> Words
          </dt>
          <dd>
            {result.words_read} of {result.word_count}
          </dd>
        </div>
        <div className="metric">
          <dt>
            <Clock size={24} strokeWidth={1.75} aria-hidden="true" /> Active time
          </dt>
          <dd>{result.active_ms !== null ? formatDuration(result.active_ms) : "Not available"}</dd>
        </div>
      </dl>
      {result.wpm_is_estimate ? (
        <p className="hint">
          Estimate: paragraph mode assumes you read every word. This passage has no comprehension questions yet, so
          there is no comprehension score or Effective WPM for this reading.
        </p>
      ) : (
        <p className="hint">Measured from the words shown and the time they were on screen.</p>
      )}
      {result.wpm !== null && result.wpm > 1000 ? (
        <p className="badge" role="note" data-testid="reading-too-fast">
          Unusually fast (over 1,000 WPM). It looks like this passage was finished very quickly — re-read at your
          normal pace for an accurate measurement.
        </p>
      ) : null}
      {result.assisted ? (
        <p className="badge" data-testid="reading-assisted">
          Assisted reading: you used translation, so this result is not compared with or used for your baseline.
        </p>
      ) : null}
      <div className="next-action">
        <Link href={`/activities/${encodeURIComponent(result.id)}`} className="btn primary">
          <Lightbulb size={20} strokeWidth={1.75} aria-hidden="true" />
          <span>Go deeper: outline, analogy, recall</span>
        </Link>
      </div>
      <div className="actions secondary-actions">
        <Link href="/read" className="btn">
          Choose another passage
        </Link>
        <button type="button" className="btn" onClick={onAgain}>
          Read again
        </button>
      </div>
    </section>
  );
}
