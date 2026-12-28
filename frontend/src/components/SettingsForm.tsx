"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { LANGUAGES, languageLabel, RANGES, type Language, type Mode, type Settings } from "@/lib/settings";
import { TypographyControls } from "./TypographyControls";
import { TypographyPreview } from "./TypographyPreview";

export function SettingsForm({ initial, onSaved }: { initial: Settings; onSaved?: (s: Settings) => void }) {
  const router = useRouter();
  const [value, setValue] = useState<Settings>(initial);
  const [status, setStatus] = useState<{ kind: "ok" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);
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

      <section aria-labelledby="delete-account-title" style={{ marginTop: "2rem" }}>
        <h2 id="delete-account-title">Delete account</h2>
        <p className="hint">
          Permanently deletes your account, settings, sessions, reading history, quiz results, baselines, and activity
          answers. This cannot be undone.
        </p>
        {!deleteOpen ? (
          <button type="button" className="btn" onClick={() => setDeleteOpen(true)}>
            Delete my account
          </button>
        ) : (
          <form
            aria-label="Confirm account deletion"
            onSubmit={async (e) => {
              e.preventDefault();
              setDeleteError(null);
              if (!deletePassword) {
                setDeleteError("Enter your current password to delete your account.");
                return;
              }
              setDeleting(true);
              try {
                await api.deleteAccount(deletePassword);
                router.push("/");
              } catch (err) {
                setDeleteError(err instanceof ApiError ? err.message : "Could not delete your account. Try again.");
              } finally {
                setDeleting(false);
              }
            }}
          >
            {deleteError ? (
              <p className="error banner" role="alert">
                {deleteError}
              </p>
            ) : null}
            <div className="field">
              <label htmlFor="delete-account-password">Current password</label>
              <input
                id="delete-account-password"
                type="password"
                autoComplete="current-password"
                value={deletePassword}
                onChange={(e) => setDeletePassword(e.target.value)}
              />
            </div>
            <div className="actions">
              <button
                type="button"
                className="btn ghost"
                disabled={deleting}
                onClick={() => {
                  setDeleteOpen(false);
                  setDeletePassword("");
                  setDeleteError(null);
                }}
              >
                Cancel
              </button>
              <button type="submit" className="btn primary" disabled={deleting}>
                {deleting ? "Deleting…" : "Confirm delete account"}
              </button>
            </div>
          </form>
        )}
      </section>
    </main>
  );
}
