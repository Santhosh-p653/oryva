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
| 5 | Reverse outlining, analogy and recall, with spoken answers through **Dictate** (`/v2/dictate`) and grading by `sarvam-105b` | Built and tested against mocks. Open: golden set, live Dictate check, review. See [Phase 5 checklist](#phase-5-checklist) |
| ADR-008 | Bulbul (listen), Mayura (translate), Saaras v4 batch (oral reading), Prism and open-weight models (checked question drafts), `ai_usage` and daily budget. Migrations `0006`, `0007` | Built and tested against mocks. Not verified live (no report in `eval/results/`). Open-weight models off for every language. See [ADR-008](adr/ADR-008-sarvam-products.md) |
| v3.0 | Stateless **Document AI Parse** (`/doc-ai/v1/job/parse`), **Transliterate** (`/transliterate`), and official **Sarvam Voice Agents (Samvaad)** (`@sarvam/voice-agents-sdk` via server-side signed-URL proxy) on `/tools/scan`; family-feedback case study and full doc sync | Built & released (`v3.0` / `v3`, 2026-12-27); tested against mocks, live Sarvam checks pending. See [v3.0 checklist](#v30-checklist) |
| Release Video & Dubbing | **Content Studio / Dubbing** client (`dubbing_client.py`, 12 target languages, Odia `or-IN`), `scripts/dub_demo_video.py`, `docs/demo/v3-recording-script.md`, automated 1080p Playwright + ffmpeg pipeline (`.github/workflows/release-video.yml`, `npm run video:generate`, `docs/release-video.md`), and **Bulbul TTS English + Tamil narration** (`scripts/narrate_release_video.py`) | **Implemented & verified live on `v4`** (run `52148212961`, 2026-12-27): 1080p MP4s with real English & Tamil Bulbul audio + `.srt` captions uploaded to GitHub Release `v4`. Content Studio Dubbing API remains mock-tested. See [Release video & Dubbing checklist](#release-video-and-dubbing-checklist) |
| v5 / v6 | Stateless **Content Studio / Dubbing** web module (`/api/tools/dub`, `ContentStudioDubTool.tsx`), **Fast CI** / **Full CI**, **10 captured module screenshots** (`docs/screenshots/`), **~80s EN+TA Bulbul-narrated release videos** (`v5`), **live AWS Lightsail deployment** (`http://43.205.196.236:3000`), and verified live SEO (`robots.txt`, `sitemap.xml`) | **Deployed & verified live (`v6`, 2026-12-28)**. `lightsail-deploy.yml` removed in `v6` so tag pushes do not interfere with the live server. Content Studio Dubbing API remains mock-tested |
| v7 | **Live HTTPS (`https://oryva.duckdns.org`)** via DuckDNS + Caddy Let's Encrypt; **live Bulbul TTS fix** (`/data/audio_cache`, `8fed40a`); **5 more verbatim Aesop fables** (38 passages / 152 MCQs); **Daily Newspaper RSS (`/news`)** verified live (36 items, 0 failed feeds); **stdlib OLS + EMA + Z-score analytics & multi-chart Dashboard** with language filter; **Delete account** (`DELETE /api/auth/me`); **`> 1,000 WPM` warning**; **Forgot password? note**; clean Samvaad alerts; **Phase 5 golden set** (`test_active_learning_golden.py`); Round 2 case study | **Released & live (`v7`, 2026-12-29)**. Open: resolve Samvaad `401` on `apps.sarvam.ai`, live owner checks of remaining Sarvam APIs, native-speaker review of the 27 passages in the 9 newer languages |
| 6 | Guided pace and controlled comparisons | Not started |
| 7 | Analytics and personalization | Lightweight stdlib analytics (**OLS + EMA + Z-score**) and multi-chart Dashboard shipped in `v7` |
| 8 | Hardening and deployment | **Live over HTTPS at `https://oryva.duckdns.org`** (AWS Lightsail Mumbai `43.205.196.236` + DuckDNS + Caddy Let's Encrypt). See [deployment.md](deployment.md) |

Post-MVP: delayed recall, Magnetic Memory, Zeigarnik features, saving uploaded documents as personal passages, RAG/knowledge-base retrieval, and voice commands. Read-aloud (Bulbul), whole-passage speech-to-text (Saaras batch), Document AI parse, Transliterate, and live Sarvam Voice Agents (Samvaad) are built.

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
- Phase 5: grade a reader's reverse outline, analogy or recall answer against the passage. Superseded in detail by [ADR-007](adr/ADR-007-active-learning-evaluation.md): structured feedback, no numeric score.

**Dictate** ([overview](https://docs.sarvam.ai/api/api-guides-tutorials/dictate/overview))
- Phase 5: the reader says the answer aloud. The browser records a clip of 30 s or less and sends it to our backend, which calls `POST /v2/dictate` with the passage's language code (any of the 23 Dictate languages) and `style.preset="none"`. Both `text` and `transcript` are kept; the reader edits the text, and the edited text is graded (ADR-007).
- Dictate has no browser tokens, so audio always goes through our server; the key never reaches the browser.
- Check `degraded` in every response. Price: ₹0.50 per audio minute on Pay as you go. A `429` comes with `Retry-After`.
- The docs show pre-release SDK `sarvamai 0.1.49a1`. Confirmed: `client.dictate.transcribe` exists in the installed `0.1.52` (2026-12-26).
- Later: voice commands ("pause", "next") through the live socket `WSS /v2/dictate/ws`, opened from the server.

## Phase 5 checklist

Spec: `.kiro/specs/phase-5-active-learning/` (owner approved D1 to D6, 2026-12-26). Rules: [ADR-007](adr/ADR-007-active-learning-evaluation.md). Pushed in commit `040b772`.

- [x] Dictate client (`ai/sarvam/dictate_client.py`): clip route, language from the passage, `style.preset="none"`, `degraded` handled, errors without provider text. The chat client's retry loop moved into the shared `call_with_retry`, with no change in behaviour
- [x] Dictate language codes for all 23 documented languages (`languages/dictate.py`; Odia `or-IN`)
- [x] Tables `passage_key_ideas` and `activity_attempts`, migration `0005_active_learning` (renumbered after the owner's `0004`)
- [x] Grounded evaluation (`ai/sarvam/evaluation.py`): strict schema, no score, quote checks, level caps, language check, injection-safe prompts. Key ideas drafted once per passage as `UNREVIEWED`
- [x] API (`active_learning/`): activity options, transcribe (raw audio body, no new dependency), submit, retry evaluation, history. Login, Origin check, per-user access, rate limits
- [x] Frontend `/activities/[sessionId]`: reverse outline (3 parts), analogy (model concept or the reader's own), recall, `VoiceInput` with microphone and error handling, `EvaluationView`, revisions, history. Linked from the quiz result
- [x] Tests (2026-12-26): backend full suite 308 passed; new frontend tests 22 passed; `tsc --noEmit` clean; `next build` passed
- [ ] Frontend full suite: 75 of 76 passed at the last run. The failure was `BaselineSummary` expecting 2 languages after the 11-language change; the owner's commit `6f7a0d4` updated those tests. Re-run pending
- [x] Golden set of hand-written answers (strong, partial, wrong, invented, injection) run through the pipeline against mocks (`backend/tests/test_active_learning_golden.py`, 2026-12-28)
- [ ] `scripts/verify_sarvam_dictate.py` for the owner to run with a WAV file. Needs the AGENTS.md rule 6 exception
- [ ] Review pass for regressions and security
- [x] `context.md` for `backend/app/active_learning/` and the new frontend files in `components/` and `lib/` context files
- [ ] Not verifiable by the agent: real Sarvam calls for evaluation and Dictate, a real microphone, screen-reader behaviour

## Frontend UX and SEO

Branch `feat/frontend-ux` (2026-12-27). Tokens in [design-guide.md](design-guide.md), layout rules in [ui-style-guide.md](ui-style-guide.md), URLs and indexing in [seo.md](seo.md). Frontend only; no backend changes.

- [x] Performance: `next dev --turbopack`; `middleware.ts` redirect to `/login?next=`; skeletons in RequireAuth and the main pages; `next/dynamic` for RsvpReader, OralReading, ListenControl (PassageListen) and the activity hub (VoiceInput); Inter through `next/font` with an adjusted fallback
- [x] Design tokens: warmer neutrals, larger heading scale, card shadows, one hero gradient, dark mode kept, `lucide-react` icons at 20 and 24px. New colour pairs checked in `lib/contrast.ts`
- [x] App frame: AppShell with nav (`aria-current`) and account menu, focus mode while reading, left-aligned pages
- [x] Dashboard: next step (calibrate or continue), last 5 readings, baseline tiles with the speed change, empty states
- [x] Reading flow: passage cards with estimated time, focus bar with progress and exit, Space and arrow-key shortcuts with a visible hint, three result tiles then one primary next action; Listen, Translate and Oral reading kept in the flow; assisted readings marked on both result cards
- [x] Public pages `/`, `/library`, `/privacy`; SEO metadata, Open Graph image, icon, robots, sitemap, noindex on app routes, JSON-LD
- [x] Tests: middleware, next step, estimate, shortcuts, metadata, robots, sitemap, noindex, JSON-LD, axe on the new pages and components
- [ ] Library topic and level tags: need `topic` and `level` in `content/curated/passages.json` (owner)
- [ ] Hero screenshot: the hero shows example tiles built in HTML, labelled as example numbers, until real screens are captured
- [ ] Lighthouse scores and Playwright screenshots (light and dark, 360 and 1280 px): not run yet
- [ ] Privacy contact address and in-app account deletion (needs a backend route)

## v3.0 checklist

Released on `master` (tag `v3.0`, commit `196d235`; docs synced in `5791fdd`, 2026-12-27). Feedback context: [case-study.md](case-study.md).

- [x] Document AI Parse client (`backend/app/ai/sarvam/doc_ai_client.py`) and `POST /api/tools/doc-parse` (stateless, PDF/PNG/JPEG/TIFF, max 5 MB, temp files deleted in `finally`, NFC-normalized ordered block text)
- [x] Transliterate client (`backend/app/ai/sarvam/transliterate_client.py`) and `POST /api/tools/transliterate` (≤1,000 chars, 11 languages, `od-IN` for Odia)
- [x] Sarvam Voice Agents (Samvaad) integration using official `@sarvam/voice-agents-sdk` (`ConversationAgent` + `BrowserAudioInterface`) in `frontend/src/components/SamvaadVoiceAssistant.tsx`
- [x] Server-side FastAPI signed-URL proxy (`samvaad_client.py`, `GET /api/sarvam/config`, `GET /api/sarvam/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url`) with strict `(org_id, workspace_id, app_id)` allowlist; `SARVAM_API_KEY` never leaves the server
- [x] Unified `/tools/scan` UI (`ScanTransliterateTool.tsx`) with `Scan` nav link, `noindex` metadata, middleware guard, Tamil-first + Tanglish + English modes, live transcripts, listening/speaking indicators, mute, stop, reconnect, HTTPS/mic-permission checks, and Document AI context handoff
- [x] Removed unused duplicate Option-B Voice Coach draft files so only one voice assistant exists
- [x] Offline tests: `test_doc_transliterate.py`, `test_samvaad.py`, `ScanTransliterateTool.test.tsx`, `SamvaadVoiceAssistant.test.tsx`; fixed CI failures in `aiProducts.test.tsx` (`ListenControl`), `ScanTransliterateTool.test.tsx`, and `seo.test.ts`
- [x] Fixed `@sarvam/voice-agents-sdk@0.0.42`'s bogus `node@26` peer shim in `.github/workflows/ci.yml` and `frontend/Dockerfile`
- [x] Merged feature branches into `master`, removed merged branches/worktrees, tagged and published GitHub Release `v3.0`
- [x] Rewrote `README.md` with SEO & index, added `docs/case-study.md` (grandma, mom, girlfriend feedbacks), and synced `problem.md`, `idea.md`, `architecture.md`, `high-level-design.md`, `low-level-design.md`, and `context.md` files
- [ ] Owner live verification of Document AI, Transliterate, and Samvaad (`Conversatio-d666aaff-42b8`) with real credentials in local `.env`
- [ ] Verify final `v3.0` / `196d235` Docker GHCR build finished green on GitHub Actions
- [ ] Future: save parsed documents as personal passages, add comprehension quizzes on uploaded docs, and add RAG/knowledge-base retrieval

## Release video and Dubbing checklist

Shipped on `master` and tagged **`v4`** (2026-12-27). Guides: [docs/release-video.md](release-video.md), [docs/demo/v3-recording-script.md](demo/v3-recording-script.md).

### Implemented & verified
- [x] `backend/app/ai/sarvam/dubbing_client.py`: official `sarvamai` 0.1.52 `client.dubbing` wrapper (`create`, `upload`, `start`, `get_live_status`, `get_export_status`), 12 target languages (Odia `or-IN`, Assamese `as-IN`), `video`/`audio`/`srt` exports, limiter (`dubbing: 10`), pricing (`₹40/min/lang`) — mock-tested
- [x] `scripts/dub_demo_video.py`: English (`en-IN`) + Tamil (`ta-IN`) dubbing, `--all-subtitles` SRT export for all 12 languages, `--dry-run`, `--max-inr`, interactive prompt, and `--yes` — mock-tested
- [x] `docs/demo/v3-recording-script.md` & `docs/demo/subtitles/context.md`: ~90 s script, English narration, Tamil reference narration, all-12 subtitle checklist, Windows commands
- [x] `frontend/playwright.release.config.ts` & `frontend/e2e/release.spec.ts`: deterministic 1920×1080 walkthrough (no secrets, no real user data, no live AI calls) — verified live in GH Actions
- [x] `scripts/generate_release_video.mjs` & `npm --prefix frontend run video:generate`: encodes 1080p MP4 (`libx264`, `yuv420p`, `+faststart`, embedded English `.srt`) — verified live in GH Actions
- [x] `scripts/narrate_release_video.py` & `.github/workflows/release-video.yml`: generates **English (`aparna_en_edtech`) and Tamil (`gokul_ta_narration`) Bulbul TTS (`bulbul:v4-flash`) voiceovers**, muxes AAC audio + embedded `.srt` captions, uploads artifacts, and attaches all 4 assets to GitHub Release `v4` — **verified live** (run `52148212961`, 2026-12-27)
- [x] Offline mock tests: `backend/tests/test_dubbing.py` (3/3 passed) and `backend/tests/test_narrate_release.py` (1/1 passed)
- [x] Committed and pushed to `origin/master` and tagged `v4`

### Not implemented yet (next implementation)
- [x] **Longer, deeper release video (`v5`):** extended `frontend/e2e/release.spec.ts`, `generate_release_video.mjs`, and `narrate_release_video.py` to ~82 s covering all modules with Sarvam-focused English & Tamil narration — **verified live on `v5`** (`4.19 MB` EN + `3.67 MB` TA MP4s)
- [ ] **Domain + HTTPS reverse proxy** (Caddy/Nginx + Let's Encrypt) in front of `http://43.205.196.236:3000` so browser microphone features (Dictate, Oral Reading, Samvaad Voice Agent) work publicly over HTTPS
- [ ] **English male voice for release video:** look up the exact male English `bulbul:v4-flash` persona ID in Sarvam docs / SDK and switch the `en` narration speaker from `aparna_en_edtech`
- [ ] **More narrated video languages:** add narration scripts and `.srt` cues for additional Indian languages (`hi`, `te`, `kn`, `ml`, `bn`, `mr`, `gu`, `pa`, `or`) using the existing `--languages` flag and `SPEAKERS` map
- [ ] Owner live verification of remaining Sarvam products (Document AI, Transliterate, Samvaad `Conversatio-d666aaff-42b8`, Mayura, Saaras batch, Prism, Dictate, and Content Studio Dubbing API)
- [ ] Optional manual voiceover recording + Content Studio dubbing for all 12 `.srt` subtitle tracks
- [ ] Phases 6 (guided pace & controlled comparisons) and 7 (analytics & personalization)
- [ ] Save parsed Document AI text as personal passages with quizzes, and add RAG/knowledge-base retrieval
- [ ] Native-speaker review of the 27 passages in the 9 newer Indian languages

## Known technical debt

- Rate limiting is in memory and per process. Register is limited per client address; behind the Next.js proxy every user may share one address, so the proxy must forward the real address before deployment.
- Every Sarvam call is written to the `ai_usage` table (ADR-008); `usage.py` still defines the in-memory `UsageLog`. Prices are in `usage.py` (ADR-008).
- Phase 5 evaluation and generation stats, and the Dictate cost total, are in memory only and reset on restart.
- Passage key ideas are AI-drafted and unreviewed; there is no review screen yet.
- Tamil uses system fonts only (Noto Sans Tamil, Nirmala UI, Latha). Devices without them fall back to the default font.
- The client-side route guard is for usability; the server checks the session on every API call.
