"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { DEFAULT_SETTINGS, LANGUAGES, languageLabel, RANGES, type Goal, type Language, type Mode, type Settings } from "@/lib/settings";
import { TypographyControls } from "./TypographyControls";
import { TypographyPreview } from "./TypographyPreview";

const STEPS = ["Language and goal", "Reading comfort", "Pace"] as const;

export function OnboardingWizard({ initial = DEFAULT_SETTINGS }: { initial?: Settings }) {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [value, setValue] = useState<Settings>(initial);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);

  // Move focus to the step heading so keyboard, screen reader and voice users know where they are.
  useEffect(() => {
    heading.current?.focus();
  }, [step]);

  const patch = (p: Partial<Settings>) => setValue((v) => ({ ...v, ...p }));

  async function finish() {
    setBusy(true);
    setError(null);
    try {
      await api.saveSettings({ ...value, onboarding_completed: true });
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save your settings. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="card">
      <p className="muted" aria-live="polite">
        Step {step + 1} of {STEPS.length}
      </p>
      <h1 ref={heading} tabIndex={-1}>
        {STEPS[step]}
      </h1>
      {error ? (
        <p className="error banner" role="alert">
          {error}
        </p>
      ) : null}

      {step === 0 && (
        <form onSubmit={(e) => e.preventDefault()} aria-label="Language and goal">
          <div className="field">
            <label htmlFor="language">I want to read in</label>
            <select id="language" value={value.language_preference} onChange={(e) => patch({ language_preference: e.target.value as Language })}>
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {languageLabel(l)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="goal">My main goal</label>
            <select id="goal" value={value.goal} onChange={(e) => patch({ goal: e.target.value as Goal })}>
              <option value="general">Read better in general</option>
              <option value="study">Study and exams</option>
              <option value="work">Work documents</option>
              <option value="research">Research papers</option>
            </select>
          </div>
        </form>
      )}

      {step === 1 && (
        <div className="split">
          <TypographyControls value={value} onChange={patch} />
          <TypographyPreview language={value.language_preference} {...value} />
        </div>
      )}

      {step === 2 && (
        <form onSubmit={(e) => e.preventDefault()} aria-label="Pace">
          <div className="field">
            <label htmlFor="default_mode">Reading mode</label>
            <select id="default_mode" value={value.default_mode} onChange={(e) => patch({ default_mode: e.target.value as Mode })}>
              <option value="paragraph">Paragraph</option>
              <option value="rsvp">One word at a time</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="target_wpm">Target speed (words per minute)</label>
            <p id="target_wpm-hint" className="hint">
              Oryva never changes this for you.
            </p>
            <input
              id="target_wpm"
              type="number"
              inputMode="numeric"
              min={RANGES.target_wpm.min}
              max={RANGES.target_wpm.max}
              step={RANGES.target_wpm.step}
              value={value.target_wpm}
              aria-describedby="target_wpm-hint"
              onChange={(e) => patch({ target_wpm: Number(e.target.value) })}
            />
          </div>
        </form>
      )}

      <div className="actions">
        {step > 0 && (
          <button type="button" className="btn" onClick={() => setStep(step - 1)}>
            Back
          </button>
        )}
        {step < STEPS.length - 1 ? (
          <button type="button" className="btn primary" onClick={() => setStep(step + 1)}>
            Next
          </button>
        ) : (
          <button type="button" className="btn primary" onClick={finish} disabled={busy}>
            {busy ? "Saving" : "Finish setup"}
          </button>
        )}
      </div>
    </main>
  );
}
