"use client";

import { useRef, useState } from "react";
import { ApiError } from "@/lib/api";
import {
  aiApi,
  DOC_MAX_BYTES,
  TRANSLITERATE_MAX_CHARS,
  type ParsedDocumentResult,
  type TransliterateResult,
} from "@/lib/aiProducts";
import { LANGUAGES, LANGUAGE_NAMES, languageLabel, type Language, type Settings } from "@/lib/settings";
import { ContentStudioDubTool } from "./ContentStudioDubTool";
import { SamvaadVoiceAssistant } from "./SamvaadVoiceAssistant";

const ACCEPTED_TYPES = "application/pdf,image/png,image/jpeg,image/tiff";

export function ScanTransliterateTool({ settings }: { settings: Settings }) {
  const defaultSource: Language = settings.language_preference || "ta";
  const defaultTarget: Language = defaultSource === "en" ? "ta" : "en";

  const [file, setFile] = useState<File | null>(null);
  const [sourceLang, setSourceLang] = useState<Language>(defaultSource);
  const [targetLang, setTargetLang] = useState<Language>(defaultTarget);
  const [snippet, setSnippet] = useState("");
  const [parsed, setParsed] = useState<ParsedDocumentResult | null>(null);
  const [transliterated, setTransliterated] = useState<TransliterateResult | null>(null);
  const [status, setStatus] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [parsing, setParsing] = useState(false);
  const [transliterating, setTransliterating] = useState(false);

  const resultHeadingRef = useRef<HTMLHeadingElement>(null);
  const translitHeadingRef = useRef<HTMLHeadingElement>(null);

  async function handleParse(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setParsed(null);
    setTransliterated(null);
    if (!file) {
      setError("Choose a PDF, PNG, JPEG or TIFF file first.");
      return;
    }
    if (file.size === 0) {
      setError("The selected file is empty.");
      return;
    }
    if (file.size > DOC_MAX_BYTES) {
      setError("Choose a file smaller than 5 MB.");
      return;
    }
    setParsing(true);
    setStatus("Reading document with Sarvam Document AI…");
    try {
      const result = await aiApi.parseDocument(file, sourceLang);
      setParsed(result);
      setSnippet(result.text.slice(0, TRANSLITERATE_MAX_CHARS));
      setStatus(`Extracted ${result.pages} page${result.pages === 1 ? "" : "s"}.`);
      queueMicrotask(() => resultHeadingRef.current?.focus());
    } catch (err) {
      const message = err instanceof ApiError ? err.message : "Could not read the document.";
      setError(message);
      setStatus("");
    } finally {
      setParsing(false);
    }
  }

  async function handleTransliterate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setTransliterated(null);
    const text = snippet.trim();
    if (!text) {
      setError("Enter or extract text to transliterate.");
      return;
    }
    if (text.length > TRANSLITERATE_MAX_CHARS) {
      setError("Enter 1,000 characters or fewer.");
      return;
    }
    if (sourceLang === targetLang) {
      setError("Choose two different languages for transliteration.");
      return;
    }
    setTransliterating(true);
    setStatus("Transliterating text with Sarvam AI…");
    try {
      const result = await aiApi.transliterate(text, sourceLang, targetLang);
      setTransliterated(result);
      setStatus("Transliteration complete.");
      queueMicrotask(() => translitHeadingRef.current?.focus());
    } catch (err) {
      const message = err instanceof ApiError ? err.message : "Could not transliterate the text.";
      setError(message);
      setStatus("");
    } finally {
      setTransliterating(false);
    }
  }

  return (
    <main className="container">
      <h1>Scan and transliterate</h1>
      <p className="muted">
        Upload a small PDF or image to extract text with Sarvam Document AI, then convert up to 1,000 characters
        into another script with Sarvam Transliterate. Files are not saved and do not change your WPM or baselines.
      </p>

      <div aria-live="polite" role="status" className="muted">
        {status}
      </div>
      {error && (
        <p role="alert" className="error-text">
          {error}
        </p>
      )}

      <section className="card" aria-labelledby="scan-upload-heading">
        <h2 id="scan-upload-heading">1. Extract text from a document</h2>
        <form onSubmit={handleParse} className="stack">
          <div className="field">
            <label htmlFor="doc-file">Document file (PDF, PNG, JPEG or TIFF, max 5 MB)</label>
            <input
              id="doc-file"
              type="file"
              accept={ACCEPTED_TYPES}
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <div className="field">
            <label htmlFor="doc-source-lang">Source language</label>
            <select
              id="doc-source-lang"
              value={sourceLang}
              onChange={(e) => setSourceLang(e.target.value as Language)}
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {languageLabel(l)}
                </option>
              ))}
            </select>
          </div>
          <div>
            <button type="submit" className="btn primary" disabled={parsing}>
              {parsing ? "Extracting…" : "Extract text"}
            </button>
          </div>
        </form>
      </section>

      {parsed && (
        <section className="card" aria-labelledby="scan-result-heading">
          <h2 id="scan-result-heading" ref={resultHeadingRef} tabIndex={-1}>
            Extracted text ({LANGUAGE_NAMES[parsed.language]})
          </h2>
          <p className="muted">
            {parsed.pages} page{parsed.pages === 1 ? "" : "s"} · estimated cost ₹{parsed.cost_inr.toFixed(2)}
            {parsed.truncated_for_transliterate
              ? " · first 1,000 characters loaded below for transliteration"
              : ""}
          </p>
          <p lang={parsed.language} style={{ whiteSpace: "pre-wrap" }}>
            {parsed.text}
          </p>
        </section>
      )}

      <section className="card" aria-labelledby="scan-translit-heading">
        <h2 id="scan-translit-heading">2. Transliterate snippet</h2>
        <form onSubmit={handleTransliterate} className="stack">
          <div className="field">
            <label htmlFor="translit-target-lang">Target script / language</label>
            <select
              id="translit-target-lang"
              value={targetLang}
              onChange={(e) => setTargetLang(e.target.value as Language)}
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {languageLabel(l)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="translit-input">
              Text to transliterate ({snippet.length}/{TRANSLITERATE_MAX_CHARS} characters)
            </label>
            <textarea
              id="translit-input"
              rows={5}
              maxLength={TRANSLITERATE_MAX_CHARS}
              lang={sourceLang}
              value={snippet}
              onChange={(e) => setSnippet(e.target.value)}
            />
          </div>
          <div>
            <button type="submit" className="btn primary" disabled={transliterating}>
              {transliterating ? "Transliterating…" : "Transliterate"}
            </button>
          </div>
        </form>
      </section>

      {transliterated && (
        <section className="card" aria-labelledby="scan-translit-result-heading">
          <h2 id="scan-translit-result-heading" ref={translitHeadingRef} tabIndex={-1}>
            Transliterated text ({LANGUAGE_NAMES[transliterated.target_language]})
          </h2>
          <p className="muted">
            {transliterated.characters} characters · estimated cost ₹{transliterated.cost_inr.toFixed(2)}
          </p>
          <p lang={transliterated.target_language} style={{ whiteSpace: "pre-wrap" }}>
            {transliterated.text}
          </p>
        </section>
      )}

      <SamvaadVoiceAssistant context={parsed?.text ?? ""} />
      <ContentStudioDubTool settings={settings} />
    </main>
  );
}
