# Implementation Plan

> Replaces the earlier draft. Stack and phases follow the user's approved plan: **Next.js** (React, TypeScript) frontend, **FastAPI** backend, **SQLite** via SQLAlchemy (kept PostgreSQL-compatible), and **Sarvam AI** for AI features.

## Phase status

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundation: key config, `/health`, `check_env.py`, Sarvam integration layer, `verify_sarvam.py`, eval skeleton, schema and ADRs | Done (eval skeleton added 2026-12-26) |
| 1 | Auth, onboarding and typography settings. No AI calls. Voice-ready UI | Done (v1.0) |
| 2 | Reading engine (paragraph and RSVP modes, timing, WPM) | Done (v1.0) |
| 3 | Curated comprehension questions and multi-passage baseline calibration. No AI calls | Done (v1.0) |
| 4 | Sarvam question generation with **Token Factory** (`sarvam-105b` on `/v2/chat/completions`) | Done (owner, 2026-12-26). See Phase 0 checklist and [ADR-006](adr/ADR-006-multilingual-generation.md) |
| 5 | Reverse outlining and analogy, with spoken answers through **Dictate** (`/v2/dictate`) and grading by `sarvam-105b` | In progress. See [Phase 5 checklist](#phase-5-checklist) |
| 6 | Guided pace and controlled comparisons | Not started |
| 7 | Analytics and personalization | Not started |
| 8 | Hardening and deployment | Not started |

Post-MVP: delayed recall, Magnetic Memory, Zeigarnik features. Voice commands and text-to-speech (Sarvam STT/TTS) come after the Sarvam layer is verified.

## Phase 0 checklist

- [x] `.gitignore`, `.env.example`
- [x] `backend/app/config.py` (masked key, env wins over file, log redaction, `AINotConfiguredError`)
- [x] `scripts/check_env.py`
- [x] `GET /health` returning `ai_configured` only
- [x] Sarvam client in `backend/app/ai/sarvam/` (timeouts, retry with backoff, rate limiter, response validation, usage and cost records). Mock-tested, and confirmed once against the real API through `verify_sarvam.py`. Retry and rate-limit behaviour against the real API is still untested
- [x] `scripts/verify_sarvam.py` written, mock-tested and run by the owner with a real key: English and Tamil checks passed (`sarvam-105b`, 1076 tokens in total, 0.9 to 1.8 s per call). The first run failed because the 300-token cap was too low; the cap is now 1000
- [x] Multilingual question generation (registry, validators, generator, per-language stats) in `backend/app/languages/` and `backend/app/ai/sarvam/question_generation.py`, mock-tested ([ADR-006](adr/ADR-006-multilingual-generation.md)). All 11 languages verified by the owner's probe on 2026-12-26; the owner accepted them without a separate native-speaker review. `questions.explanation` added (migration `0004`). Open: extend `content.py` and ADR-002 beyond `en` and `ta`
- [x] `eval/dataset/v1/` and `eval/run_eval.py`: offline, checks the reviewed curated questions and scores candidate files. Gold set 30/30 (2026-12-26). Thresholds are proposals awaiting owner confirmation
- [x] `docs/schema.md` (Phase 1 tables; later tables listed as planned)
- [x] ADR-001 Sarvam integration (Proposed; confirm its TODOs: plan rate limit and prices)
- [x] ADR-002 word counting and WPM (rules from your brief; see `docs/adr/ADR-002-word-counting-and-wpm.md`)
- [x] Fixed `tests/test_sarvam_client.py::test_logs_have_no_key_or_prompt`. It failed only in the full run: `test_db.py` runs Alembic, whose `fileConfig()` disabled the existing `oryva.sarvam` logger. `migrations/env.py` now passes `disable_existing_loggers=False`. Full backend suite: 122 passed

## Phase 1 checklist

- [x] SQLite through SQLAlchemy 2 and Alembic: `users`, `user_settings`, `auth_sessions`
- [x] Auth API: register, login, logout, current user. argon2 hashes, HttpOnly SameSite=Lax cookie, `Origin` check, generic login errors, in-memory rate limits
- [x] Settings API with server-side validation and defaults; reset covers display settings only; target WPM never changes on its own
- [x] Next.js screens: welcome, register, login, onboarding (3 steps with live preview), dashboard, settings
- [x] Voice-ready markup: labels, `lang` on passages, focus on step headings, live regions
- [x] ADR-003 sessions and CSRF, ADR-004 database layer
- [x] Run and fix backend tests (`backend/tests/`)
- [x] Run and fix frontend tests: 44 passed, `tsc --noEmit` clean (2026-12-25). The second failure was a label query that also matched the slider's `<output>`
- [x] Restyle in plain CSS (`globals.css`): hover, pressed and focus states, Tamil line height, message styling. Not yet checked in a browser
- [x] Manual check at 360px width and with a screen reader (owner, 2026-12-25)
- [x] Tag `v1.0` after the tests pass

## Phase 2 checklist

- [x] ADR-002: NFC, whitespace tokens without standalone punctuation, Tamil letter count as cross-check, no cross-language comparison, active time without pauses
- [x] `backend/app/text_metrics.py` (standard library only) and tests, including Tamil and zero-width characters
- [x] Tables `passages` and `reading_sessions`, migration `0002_reading`
- [x] Curated passages from Internet Archive: 3 English (Aesop, 1919), 2 Tamil (Ponniyin Selvan, Project Madurai). Sources and licenses in `content/curated/context.md`
- [x] API: list and read passages, start a reading, finish it, history. Server checks active time against elapsed time; RSVP words shown cannot exceed the passage; sessions are per user
- [x] Paragraph mode: text hidden until Start, Pause and tab-hide stop the timer, WPM labelled an estimate
- [x] RSVP mode: one word per `60000 / pace` ms, pace adjustable while paused without changing the saved target, the changing word hidden from screen readers, WPM measured
- [x] Result screen and dashboard "Start reading" link
- [x] Backend and frontend tests for all of the above, with axe checks on the new screens
- [x] Manual check in a browser at 360px, keyboard only, and with a screen reader (owner, 2026-12-25)
- [x] A Tamil reader reviewed the Tamil passages against the Project Madurai original

## v1.0 (tagged 2026-12-25): open items closed

| Item | Result |
|---|---|
| Manual check at 360px, keyboard only, and with a screen reader (all screens) | Done by the owner |
| Tamil review of the 3 passages and 12 questions | Done; content marked `reviewed` |
| Second check of the 12 English questions | Done; content marked `reviewed` |
| Effective WPM = WPM × accuracy (ADR-005) | Confirmed by the owner |
| Prices and rate limit (ADR-001) | Sarvam list prices for `sarvam-105b` (₹10 / ₹25 per 1M tokens) in `SARVAM_105B_PRICING`; client limiter 50 per minute, under the Pay-as-you-go limit of 60 |

The eval skeleton, open at v1.0, was added on 2026-12-26.

## Phase 3 checklist

- [x] A third Tamil passage (`ta-ponniyin-selvan-1-1-c`), so each language has 3 for calibration
- [x] Hand-written multiple-choice questions: 24 in `content/curated/questions.json` (4 per passage, 4 options each). All reviewed before v1.0
- [x] Tables `questions`, `quiz_attempts` (with `kind`: `immediate`, later `delayed_recall`), `baselines` (per user per language), `reading_sessions.purpose`, migration `0003_quiz_baseline`
- [x] Quiz API: questions without answers, one immediate quiz per finished reading session, score on the server, answer key returned only after submitting
- [x] Effective WPM and calibration rules in ADR-005. **Formula WPM × accuracy needs your confirmation**
- [x] Calibration flow (`/calibrate`): 3 different passages per language in paragraph mode, then the baseline is set (median WPM and Effective WPM, mean accuracy)
- [x] Results show accuracy, Effective WPM and the change against the baseline (paragraph practice only, marked "early"); dashboard shows baselines per language
- [x] Tests: backend 145 passed (full suite), frontend 54 passed, `tsc --noEmit` clean (2026-12-25). Axe checks on quiz, result and calibration screens

## Phase 4 and 5 plan: Sarvam services (from docs.sarvam.ai, checked 2026-12-25)

**Token Factory, `sarvam-105b`** ([chat completions](https://docs.sarvam.ai/api/token-factory/chat-completions))
- Phase 4: draft multiple-choice questions for a passage. Use `client.chat.completions_v2`, `response_format` `json_schema` with `strict: true`, then validate with Pydantic (the docs say to validate even with a schema).
- `sarvam-105b` reasons by default (`low`). Reasoning counts against `max_tokens`, and on Sarvam it stays on with `json_schema`. Our live check needed about 500 to 600 tokens for a one-line reply. Decide per call between `reasoning_effort: "none"` and a large `max_tokens`, and record the choice in ADR-001.
- Generated questions are saved as `UNREVIEWED` and never replace reviewed ones without a person checking them.
- Phase 5: grade a reader's reverse outline or analogy against the passage's key facts (structured output: score and short feedback).

**Dictate** ([overview](https://docs.sarvam.ai/api/api-guides-tutorials/dictate/overview))
- Phase 5: the reader says the outline or analogy aloud. The browser records a clip of 30 s or less and sends it to our backend, which calls `POST /v2/dictate` with `language_code` `en-IN` or `ta-IN`. Dictate returns cleaned text (`text`) and the raw `transcript`; we keep both and grade `text`.
- Dictate has no browser tokens, so audio always goes through our server; the key never reaches the browser.
- Check `degraded` in every response. Price: ₹0.50 per audio minute on Pay as you go. A `429` comes with `Retry-After`.
- The docs show pre-release SDK `sarvamai 0.1.49a1`. We have `0.1.52` installed; confirm `client.dictate` exists before building on it.
- Later: voice commands ("pause", "next") through the live socket `WSS /v2/dictate/ws`, opened from the server.

## Known technical debt

- Rate limiting is in memory and per process. Register is limited per client address; behind the Next.js proxy every user may share one address, so the proxy must forward the real address before deployment.
- The Sarvam usage log is in memory only. Prices and the plan's rate limit are not configured (see ADR-001).
- Tamil uses system fonts only (Noto Sans Tamil, Nirmala UI, Latha). Devices without them fall back to the default font.
- The client-side route guard is for usability; the server checks the session on every API call.
