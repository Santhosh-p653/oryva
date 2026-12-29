# High-Level Design

> Scope: components, responsibilities, and end-to-end flows. Diagrams, metric definitions, and security rules live in [architecture.md](architecture.md); signatures and edge cases live in [low-level-design.md](low-level-design.md).

## Components (v7)

| Component | Responsibility | Phase |
|---|---|---|
| `frontend` (Next.js 15, App Router) | Public no-login pages (`/`, `/library` 8 Aesop fables, `/news` Daily Newspaper, `/privacy`), auth (with Forgot password? note), onboarding, settings (with Delete account), reading (paragraph & RSVP + `>1,000 WPM` warning), quiz, results, calibration, multi-chart dashboard (OLS/EMA/Z-score + language filter), active learning (`/activities/[sessionId]`), and `/tools/scan` (Document AI, Transliterate, Samvaad Voice Agent, Content Studio Dubbing) | 1–5, v3.0–v7 |
| `frontend/src/middleware.ts` & `Skeleton.tsx` | Advance page loading: fast unauthenticated redirect to `/login?next=`, loading skeletons, `next/dynamic` lazy loading for heavy interactive modules | UX pass |
| `backend/app/main.py` | FastAPI app factory: `/health`, auth (incl. `DELETE /api/auth/me`), settings, passages, reading sessions, quizzes, baselines, calibration, `/api/news/daily`, `/api/analytics/insights`, CORS, Origin check, startup content sync | 1–3, v7 |
| `backend/app/daily_news.py`, `analytics_ml.py` | Parallel public RSS Daily Newspaper reader (today/yesterday, vocab extraction, 15-min TTL cache) and lightweight stdlib ML analytics (OLS, EMA, Z-score outlier flags, recommendations) | v7 |
| `backend/app/models.py`, `repository.py` | SQLite via SQLAlchemy 2 + Alembic (PostgreSQL-compatible): users, settings, sessions, passages, reading sessions (`assisted`), questions (`model`, `prompt_version`), quiz attempts, baselines, key ideas, activity attempts, `ai_usage`, listening sessions, oral readings, translation cache | 1–5, ADR-008 |
| `backend/app/text_metrics.py` | NFC normalization, script-aware word/grapheme counting, WPM ([ADR-002](adr/ADR-002-word-counting-and-wpm.md)) | 2 |
| `backend/app/quiz.py` | Scoring, Effective WPM, 3-passage baseline calculation ([ADR-005](adr/ADR-005-effective-wpm-and-baseline.md)) | 3 |
| `backend/app/content.py` | Loads and validates the 33 curated passages and 132 questions across 11 languages on startup | 2, 3 |
| `backend/app/languages/` | Language registry (11 verified for chat), output validation, and per-API code tables (`codes.py`, `dictate.py`) ([ADR-006](adr/ADR-006-multilingual-generation.md)) | 4, 5, ADR-008 |
| `backend/app/active_learning/` | Reverse outline, analogy, recall; key ideas; attempts; grounded evaluation; Dictate transcription route ([ADR-007](adr/ADR-007-active-learning-evaluation.md)) | 5 |
| `backend/app/ai_features.py` | Routes for Bulbul listening + audio cache, Mayura translation, Saaras batch oral reading, Prism-checked question drafting, stateless Document AI parse (`/api/tools/doc-parse`), Transliterate (`/api/tools/transliterate`), Samvaad signed-URL proxy (`/api/sarvam/*`), and `/api/ai/usage` | ADR-008, v3.0 |
| `backend/app/oral_reading.py` | Word-level Levenshtein alignment of Saaras transcript to passage; Oral WPM | ADR-008 |
| `backend/app/ai_usage.py` | Writes `ai_usage` rows, binds requests to users, enforces `ORYVA_AI_DAILY_BUDGET_INR` | ADR-008 |
| `backend/app/ai/sarvam/` | Only outbound gateway to Sarvam AI: chat (`sarvam-105b` + open-weight), Prism, Dictate, Bulbul, Mayura, Saaras batch, Transliterate, Document AI Parse, and Samvaad signed-URL proxy | 0–v3.0 |
| `backend/app/config.py` | Only reader of `SARVAM_API_KEY`; loads `AppConfig` including `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID`, `SARVAM_APP_ID` | 0, v3.0 |
| `eval/`, `content/curated/` | Offline question quality checks and 33 curated passages + 132 questions | 0, 2, 3 |
| `backend/app/modules/` | Guided pace (Phase 6), analytics & personalization (Phase 7) | Planned |

## Request flow

1. The browser talks only to Next.js on a single origin.
2. `middleware.ts` checks for the session cookie on private routes (`/dashboard`, `/read`, `/calibrate`, `/activities`, `/tools`, `/settings`, `/onboarding`) and redirects unauthenticated visitors to `/login?next=`.
3. `next.config.mjs` forwards `/api/*` to FastAPI (`ORYVA_BACKEND_URL`, 120 s proxy timeout), keeping the session cookie first-party ([ADR-003](adr/ADR-003-sessions-and-csrf.md)).
4. FastAPI validates `Origin` on state-changing requests, verifies the session cookie on every protected route, and applies per-user rate limits and the daily AI budget on Sarvam-backed routes.

## Core data flows

### Reading, quiz, and baseline (Phases 2–3)
1. Reader selects a language, passage, and mode (paragraph or RSVP) or starts calibration.
2. Backend creates a `reading_sessions` row (`practice` or `calibration`). Browser tracks active time (pauses on Pause or tab-hide).
3. On finish, backend validates active time and computes WPM ([ADR-002](adr/ADR-002-word-counting-and-wpm.md)).
4. Quiz returns questions without answer keys; on submit, backend scores them, computes Effective WPM, returns the review key, and recalculates the baseline once 3 distinct paragraph passages are completed ([ADR-005](adr/ADR-005-effective-wpm-and-baseline.md)).

![Onboarding flow](screenshots/04-onboarding.png)
![Language switch and passage picker](screenshots/06-language-change.png)
![Tamil paragraph reading view](screenshots/07-reading-page.png)
![Dashboard and baseline progress](screenshots/05-dashboard.png)

### Active learning & voice (Phase 5)
1. Reader opens `/activities/[sessionId]` after a finished reading.
2. Optional voice input sends a ≤30 s raw audio clip to Dictate (`/v2/dictate`); editable text comes back (audio is never stored).
3. Submitting the final text saves the attempt first, screens via Prism, and requests grounded feedback from `sarvam-105b` (quotes verified, no numeric score).

### Scan, transliterate, voice agent, and Content Studio (`/tools/scan`, v3.0–v5)
1. **Document AI parse:** browser sends raw PDF/PNG/JPEG/TIFF bytes (≤5 MB) to `POST /api/tools/doc-parse?language=...`. Backend writes a temp file, calls `doc_ai_client.parse_file(...)` (submit → poll ≥5 s → fetch ordered blocks → NFC normalize), deletes the temp file, and returns `{ text, pages, cost_inr }`.
2. **Transliterate:** browser sends ≤1,000 chars + source/target languages to `POST /api/tools/transliterate`, returning converted script text and estimated cost.
3. **Sarvam Voice Agent (Samvaad):** `SamvaadVoiceAssistant` fetches non-secret config from `GET /api/sarvam/config`, then instantiates `ConversationAgent` (`apiKey: ""`, `baseUrl: "/api/sarvam/"`) with `BrowserAudioInterface`. FastAPI validates the session and app ID allowlist, injects `X-API-Key` server-side via `samvaad_client.py`, returns a single-use signed `wss://` URL, and the browser connects directly for Tamil/Tanglish/English voice conversation (with optional Document AI text passed via `agent_variables.passage_context`).
4. **Content Studio / Dubbing:** browser uploads raw MP4/WebM/MP3/WAV/M4A bytes (≤25 MB) to `POST /api/tools/dub?source=...&target=...&exports=...`, receives `202` with `job_id`, and polls `GET /api/tools/dub/{job_id}` every 5 s for progress and signed export URLs across 12 languages (Odia `or-IN`, Assamese `as-IN`).

![Sarvam AI tools hub on /tools/scan](screenshots/09-ai-tools-scan.png)
![Settings and support language](screenshots/08-settings.png)
![Login screen](screenshots/02-login.png)
![Public passage library](screenshots/10-library.png)

## AI call flow

Every AI route calls `ai/sarvam/`, which loads `SARVAM_API_KEY` via `config.py`, enforces per-family client-side rate limits (`limiter.py`), applies timeouts and backoff retries (`call_with_retry`), validates responses, maps errors to safe user messages, and records `ai_usage` rows. Without a key, AI routes return `503 ai_not_configured` while core reading, quizzes, and baselines keep working.
