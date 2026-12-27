"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { LANGUAGES, languageLabel, RANGES, type Language, type Mode, type Settings } from "@/lib/settings";
import { TypographyControls } from "./TypographyControls";
import { TypographyPreview } from "./TypographyPreview";

export function SettingsForm({ initial, onSaved }: { initial: Settings; onSaved?: (s: Settings) => void }) {
  const [value, setValue] = useState<Settings>(initial);
  const [status, setStatus] = useState<{ kind: "ok" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const patch = (p: Partial<Settings>) => setValue((v) => ({ ...v, ...p }));

  async function run(action: () => Promise<Settings>, okText: string) {
    setBusy(true);
    setStatus(null);
    try {
      const saved = await action();
      setValue(saved);
      onSaved?.(saved);
      setStatus({ kind: "ok", text: okText });
    } catch (err) {
      setStatus({ kind: "error", text: err instanceof ApiError ? err.message : "Could not reach the server." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="card">
      <h1>Settings</h1>
      <div role="status" aria-live="polite">
        {status ? <p className={status.kind === "error" ? "error banner" : "ok banner"}>{status.text}</p> : null}
      </div>
      <form
        aria-label="Settings"
        onSubmit={(e) => {
          e.preventDefault();
          void run(() => api.saveSettings(value), "Settings saved.");
        }}
      >
        <div className="field">
          <label htmlFor="language">Language</label>
          <select id="language" value={value.language_preference} onChange={(e) => patch({ language_preference: e.target.value as Language })}>
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {languageLabel(l)}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="support_language">Support language (for translations)</label>
          <select
            id="support_language"
            aria-describedby="support_language-hint"
            value={value.support_language ?? "en"}
            onChange={(e) => patch({ support_language: e.target.value as Language })}
          >
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {languageLabel(l)}
              </option>
            ))}
          </select>
          <p className="hint" id="support_language-hint">
            Selected sentences and AI feedback can be translated into this language. A reading where you use
            translation is marked assisted and does not count toward your baseline.
          </p>
        </div>
        <div className="split">
          <TypographyControls value={value} onChange={patch} />
          <TypographyPreview language={value.language_preference} {...value} />
        </div>
        <div className="field">
          <label htmlFor="default_mode">Reading mode</label>
          <select id="default_mode" value={value.default_mode} onChange={(e) => patch({ default_mode: e.target.value as Mode })}>
            <option value="paragraph">Paragraph</option>
            <option value="rsvp">One word at a time</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="target_wpm">Target speed (words per minute)</label>
          <input
            id="target_wpm"
            type="number"
            inputMode="numeric"
            min={RANGES.target_wpm.min}
            max={RANGES.target_wpm.max}
            step={RANGES.target_wpm.step}
            value={value.target_wpm}
            onChange={(e) => patch({ target_wpm: Number(e.target.value) })}
          />
        </div>
        <div className="actions">
          <button
            type="button"
            className="btn"
            disabled={busy}
            onClick={() => void run(api.resetSettings, "Display settings reset to defaults.")}
          >
            Reset display to defaults
          </button>
          <button type="submit" className="btn primary" disabled={busy}>
            Save settings
          </button>
        </div>
      </form>
    </main>
  );
}
