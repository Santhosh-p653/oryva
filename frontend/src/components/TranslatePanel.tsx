"use client";

import { useState } from "react";
import { aiApi, type Translation } from "@/lib/aiProducts";
import { ApiError } from "@/lib/api";

/**
 * Translate one sentence the reader selected in the passage into their support language (Mayura).
 * Any use marks the reading session assisted, which keeps it out of baselines.
 */
export function TranslatePanel({ sessionId, onAssisted }: { sessionId: string; onAssisted?: () => void }) {
  const [result, setResult] = useState<Translation | null>(null);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  async function translate() {
    const text = (window.getSelection()?.toString() ?? "").trim();
    if (!text) {
      setStatus("Select a sentence in the passage first.");
      return;
    }
    setBusy(true);
    setStatus("Translating");
    try {
      const r = await aiApi.translateSentence(sessionId, text.slice(0, 1000));
      setResult(r);
      setStatus("Translation ready. This reading is now marked assisted.");
      onAssisted?.();
    } catch (err) {
      setStatus(err instanceof ApiError ? err.message : "Translation is not available right now.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="translate" aria-label="Translate a sentence">
      <button
        type="button"
        className="btn"
        onMouseDown={(e) => e.preventDefault() /* keep the text selection */}
        onClick={() => void translate()}
        disabled={busy}
      >
        Translate selected sentence
      </button>
      <p className="hint" role="status" aria-live="polite">
        {status}
      </p>
      {result ? (
        <p lang={result.target_language} className="translation">
          {result.text}
        </p>
      ) : null}
      <p className="hint">
        Machine translation by Sarvam Mayura. Using it marks this reading as assisted: it is not compared with or
        used for your baseline.
      </p>
    </section>
  );
}
