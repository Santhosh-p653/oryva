import Link from "next/link";
import type { ReadingResult } from "@/lib/api";
import { formatDuration } from "@/lib/reading";

export function ReadingResultCard({ result, onAgain }: { result: ReadingResult; onAgain: () => void }) {
  return (
    <section aria-labelledby="result-title" className="result">
      <h1 id="result-title" tabIndex={-1}>
        Reading result
      </h1>
      <p className="muted">{result.passage_title}</p>
      <dl className="metrics">
        <div className="metric">
          <dt>Speed</dt>
          <dd data-testid="result-wpm">
            {result.wpm !== null ? `${Math.round(result.wpm)} WPM` : "Not available"}
          </dd>
        </div>
        <div className="metric">
          <dt>Words</dt>
          <dd>
            {result.words_read} of {result.word_count}
          </dd>
        </div>
        <div className="metric">
          <dt>Active time</dt>
          <dd>{result.active_ms !== null ? formatDuration(result.active_ms) : "Not available"}</dd>
        </div>
      </dl>
      {result.wpm_is_estimate ? (
        <p className="hint">
          Estimate: paragraph mode assumes you read every word. Comprehension questions arrive in a later phase.
        </p>
      ) : (
        <p className="hint">Measured from the words shown and the time they were on screen.</p>
      )}
      <div className="actions">
        <Link href="/read" className="btn">
          Choose another passage
        </Link>
        <button type="button" className="btn primary" onClick={onAgain}>
          Read again
        </button>
      </div>
    </section>
  );
}
