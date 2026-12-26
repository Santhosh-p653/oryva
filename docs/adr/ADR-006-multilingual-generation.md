# ADR-006: Multilingual question generation

Status: Proposed. Date: 2026-12-26. Implemented in `backend/app/languages/`, `backend/app/ai/sarvam/question_generation.py` and `scripts/verify_sarvam_languages.py`.

## Audit: what Sarvam documents for `sarvam-105b` on `POST /v2/chat/completions` (checked 2026-12-26)

- `GET https://api.sarvam.ai/v2/models` lists `sarvam-105b` with endpoints `/v2/chat/completions` and `/v2/responses`, status `ga`, reasoning can be turned off with `reasoning_effort: "none"`. It has no language field.
- The [Sarvam-105B page](https://docs.sarvam.ai/api/token-factory/models/sarvam-105b) says "10 most-spoken Indian languages + English; native script, romanized, and code-mixed input". The [Supported languages page](https://docs.sarvam.ai/api/getting-started/supported-languages#chat-models) says the same and adds that chat models take no language code: the prompt language selects the output language.
- **No docs page names the 10 Indian languages.** Whether Odia or Punjabi is among them is not documented. The docs assistant could not confirm it either.
- The language tables for translation (11 and 23 languages), transliteration, document and speech APIs are for those APIs. They are not evidence for chat and are not used as evidence here.
- Real evidence: ADR-001 records English and Tamil replies from `sarvam-105b` on this endpoint (2026-12-25, greeting level).

Result at first: English and Tamil verified, the other nine unverified.

**Update 2026-12-26: all 11 verified.** The owner ran `scripts/verify_sarvam_languages.py` with a real key. Every language passed: the reply was 100% in the expected script for en, hi, ta, te, kn, ml, bn, mr, gu, pa and or. 11 requests, 568 tokens, about ₹0.0077 at list price. The registry now marks all 11 `verified` with `verified_on` 2026-12-26. This is a one-sentence script check. It does not show question quality, grammar or meaning. The owner accepted the languages without a separate native-speaker review.

## Decision

- `backend/app/languages/registry.py` is the single registry. Each entry has name, native name, code, Sarvam BCP-47 code (Odia is `od-IN`; chat takes no code), support status (`verified`, `unverified`, `unsupported`), evidence text, and a `ValidationConfig`.
- Codes are the ones stored in `passages.language` (`en`, `hi`, `ta`, `te`, `kn`, `ml`, `bn`, `mr`, `gu`, `pa`, `or`).
- Generation is available only when the status is `verified`. Status changes by editing the registry after `scripts/verify_sarvam_languages.py` passes for that language. The user runs the script; agents never do. The script makes one request per language, checks the reply's script, and prints which entries to change. A pass is greeting-level evidence of script only.
- The language is read from `passages.language`. Callers cannot override it.
- Output language: the prompt asks for questions, options and explanations in the passage's language and script and forbids translation. The passage is sent exactly as stored, and a passage whose script does not match its label is refused before any request. Output in another script fails the quality check, so a silent switch to English is a counted failure.
- Unavailable languages raise `LanguageError`, whose `to_dict()` gives `{"error": {"code", "message", "language", "details"}}`. Codes: `language_unknown`, `language_not_verified`, `language_not_supported`, `passage_language_mismatch`, `passage_not_found`, `invalid_model_output`, `quality_check_failed`. `details.available_languages` lists what can be generated now.
- Validation is modular: validators are functions registered by name (`register_validator`) and each language lists the names it runs. Defaults: `structure` (lengths, 2 to 6 distinct options, answer index, explanation present), `script` (share of letters in the expected script: 0.7 for Indic scripts, 0.9 for English), `function_words` (warning only; Hindi and Marathi share Devanagari, so common words of the other language outnumbering ours is flagged). These checks do not judge grammar or meaning. A native-speaker review is still needed before a language is offered to readers.
- The request uses `reasoning_effort: "none"` and `max_tokens: 4000` (Starter cap is 4096; Indic scripts use many tokens). One attempt per request, no regeneration loop. Transport retries stay in the client.
- Per-language counts (`GenerationStats`): attempts (requests that reached Sarvam), successes, failures with reasons, and rejections before Sarvam. Success rate = successes / attempts. Counts are in memory, like `UsageLog`; saving them in the database belongs to Phase 4.

## Consequences

- All 11 languages can generate since the probe on 2026-12-26. A language whose status is set back to `unverified` or `unsupported` returns `language_not_verified` or `language_not_supported`.
- Questions have an `explanation`, but the `questions` table has no such column and `QuestionIn` forbids extra fields. Storing generated questions needs a migration and is not part of this change.
- `content.PassageIn.language` still accepts only `en` and `ta`, and ADR-002 defines word counting for those two only. Passages in the other languages cannot be loaded until content exists and ADR-002 is extended. No passage text was invented.
- The multilingual test fixtures are short synthetic sentences, not reviewed by native speakers.
- If a probe shows a language is not supported, set its status to `unsupported`. If Sarvam later names the languages, update the evidence text.
