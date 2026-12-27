"use client";

import { useEffect, useState } from "react";
import { aiApi, type GeneratedQuestion } from "@/lib/aiProducts";
import { ApiError } from "@/lib/api";
import type { Language } from "@/lib/settings";

/**
 * AI-drafted questions for a passage, each labelled with the model that wrote it. They are UNREVIEWED and are
 * never part of the quiz, accuracy, Effective WPM or the baseline.
 */
export function GeneratedQuestions({ passageId, language }: { passageId: string; language: Language }) {
  const [items, setItems] = useState<GeneratedQuestion[]>([]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    aiApi.generatedQuestions(passageId).then(setItems, () => undefined);
  }, [passageId]);

  async function draft() {
    setBusy(true);
    setStatus("Drafting questions");
    try {
      const r = await aiApi.draftQuestions(passageId);
      setItems((old) => [...old, ...r.saved]);
      setStatus(
        `${r.saved.length} new question(s) kept after the checks.` +
          (r.prism_checked ? "" : " The answerability check was not available, so only the quote check ran."),
      );
    } catch (err) {
      setStatus(err instanceof ApiError ? err.message : "Questions could not be drafted right now.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="generated" aria-labelledby={`gen-${passageId}`}>
      <h2 id={`gen-${passageId}`}>AI-drafted practice questions</h2>
      <p className="hint">
        Unreviewed. Drafted by an AI model, checked against the passage, and not part of your score.
      </p>
      {items.length ? (
        <ol>
          {items.map((q) => (
            <li key={q.id}>
              <p lang={language}>{q.prompt}</p>
              <ul>
                {q.options.map((o, i) => (
                  <li key={i} lang={language}>
                    {o}
                  </li>
                ))}
              </ul>
              <p className="muted">
                {q.review_status} · model {q.model} · prompt {q.prompt_version}
              </p>
            </li>
          ))}
        </ol>
      ) : null}
      <div className="actions">
        <button type="button" className="btn" onClick={() => void draft()} disabled={busy}>
          Draft questions with AI
        </button>
      </div>
      <p className="hint" role="status" aria-live="polite">
        {status}
      </p>
    </section>
  );
}
