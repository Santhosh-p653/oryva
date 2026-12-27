# Oryva

A reading speed and comprehension trainer for English and 10 Indian languages, with AI features from [Sarvam AI](https://www.sarvam.ai/). Licensed under Apache-2.0.

**Status labels used in this file**

- **Verified live**: a report in `eval/results/` shows a pass. That folder does not exist yet, so no feature here is marked verified live.
- **Tested against mocks**: built, with offline tests that replace Sarvam with fakes.
- **Built, no AI**: built and covered by offline tests; makes no Sarvam call.
- **Planned**: not built.

## Problem statement

Most speed-reading tools measure how fast the eyes move and ignore whether the reader understood the text. Most support only English, although Indian languages use different scripts and word structures. Details: [docs/problem.md](docs/problem.md).

## Solution

Oryva times a reading, asks questions about it, and reports speed and understanding together. These parts of the design are Oryva's own:

- **Effective WPM against a separate baseline per language.** Effective WPM = WPM × quiz accuracy. Each reader calibrates one baseline per language from 3 different passages read in paragraph mode, each followed by its quiz. Readings are never compared across languages. Rules: [ADR-005](docs/adr/ADR-005-effective-wpm-and-baseline.md); word counting per script: [ADR-002](docs/adr/ADR-002-word-counting-and-wpm.md).
- **Assisted readings stay out of the baseline.** Translating a sentence during a reading marks the session `assisted`. Assisted sessions never feed a baseline and get no baseline comparison (`backend/app/main.py`, `backend/app/ai_features.py`).
- **AI feedback with checked quotes and no numeric score.** After a reading, the reader can write or say a reverse outline, an analogy or a recall answer, and `sarvam-105b` reviews it. The reply schema has no score field. Every passage quote in the feedback must occur in the passage, and every quoted reader claim must occur in the reader's answer; anything else is dropped. Rule-based caps limit the overall level, and feedback must be in the passage's language ([ADR-007](docs/adr/ADR-007-active-learning-evaluation.md), `backend/app/ai/sarvam/evaluation.py`).
- **Oral WPM from word alignment.** When the reader reads aloud, Saaras transcribes the recording and `backend/app/oral_reading.py` aligns the transcript to the passage word by word (Levenshtein). Oral WPM = matched words / audio minutes. Recognition errors count as substitutions, so the figure is a lower bound. It never changes silent-reading WPM or the baseline.
- **Prism checks that AI-drafted questions are answerable from the passage.** A drafted question must pass, in order: the schema; the language and script checks; an evidence quote of at least 8 characters that occurs in the passage; and Sarvam Prism judging it answerable from the passage alone with P(yes) ≥ 0.9. Drafts are stored `UNREVIEWED` and never enter the quiz, accuracy, Effective WPM or baselines ([ADR-008](docs/adr/ADR-008-sarvam-products.md)).

## Architecture

```mermaid
flowchart LR
    U([Browser]) --> FE[Next.js frontend]
    FE -- "/api, same origin" --> API[FastAPI: main.py]
    API --> CORE[text_metrics.py, quiz.py]
    API --> AL[active_learning/]
    API --> AF[ai_features.py]
    AF --> OR[oral_reading.py]
    API --> DB[(SQLite: SQLAlchemy + Alembic)]
    AL --> SV[ai/sarvam/ clients]
    AF --> SV
    AL --> USE[ai_usage.py: usage rows, daily budget]
    AF --> USE
    USE --> DB
    CFG[config.py: only reader of SARVAM_API_KEY] --> SV
    SV -. "chat, Prism, Dictate, Bulbul, Mayura, Saaras batch" .-> S[(Sarvam API)]
```

Only `config.py` reads the key and only `backend/app/ai/sarvam/` calls Sarvam. The key never reaches the browser. More diagrams: [docs/architecture.md](docs/architecture.md). Tables: [docs/schema.md](docs/schema.md).

## Tech stack

| Layer | Tools (from `backend/requirements.txt` and `frontend/package.json`) |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript, plain CSS, `lucide-react` icons |
| Backend | Python, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, argon2-cffi, `regex` |
| Database | SQLite, kept PostgreSQL-compatible ([ADR-004](docs/adr/ADR-004-database-layer.md)) |
| AI | Official `sarvamai` SDK 0.1.52 |
| Tests | pytest, pytest-asyncio, respx; vitest, jsdom, Testing Library, axe-core |
| Delivery | Dockerfiles, GitHub Actions (CI and GHCR images), Docker Compose |

## Implemented features

| Feature | Status |
|---|---|
| Accounts: register, login, logout; argon2, HttpOnly cookie sessions, Origin check, rate limits | Built, no AI |
| Onboarding and reading-comfort settings with live preview; light and dark themes | Built, no AI |
| 11 languages: English, Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Odia; 33 curated passages (3 per language), 132 questions | Built, no AI |
| Reading engine: paragraph mode (WPM labelled an estimate) and RSVP mode (WPM measured), pause-aware timing | Built, no AI |
| Comprehension quiz, Effective WPM, 3-passage baseline per language, change against the baseline | Built, no AI |
| Dashboard (next step, recent readings, baselines); public home, library and privacy pages | Built, no AI |
| Active learning: reverse outline, analogy, recall, with grounded feedback from `sarvam-105b` | Tested against mocks |
| Spoken answers through Dictate | Tested against mocks |
| Listen to a passage or to feedback (Bulbul) | Tested against mocks |
| Translate one sentence, or the feedback, into a support language (Mayura); marks the reading assisted | Tested against mocks |
| Oral reading of a whole passage (Saaras batch) with oral WPM | Tested against mocks |
| AI-drafted quiz questions checked by Prism, labelled `UNREVIEWED` | Tested against mocks |
| `ai_usage` table and per-user daily AI budget (`ORYVA_AI_DAILY_BUDGET_INR`, default ₹5) | Tested against mocks |
| Guided pace and controlled comparisons (Phase 6) | Planned |
| Analytics and personalization (Phase 7) | Planned |

Phase checklist: [docs/implementation-plan.md](docs/implementation-plan.md).

## User workflow

The screenshots are not in the repository yet. Each embed is commented out until its file exists in `docs/assets/screenshots/`.

1. **Home page.** Open the public home page and choose to sign up.
   <!-- ![Oryva public home page with a sign-up button](docs/assets/screenshots/01-landing.png) -->
   <!-- *The public home page.* -->
2. **Register** with an email and a password.
   <!-- ![Registration form with email and password fields](docs/assets/screenshots/02-register.png) -->
   <!-- *Creating an account.* -->
3. **Onboarding.** Choose a language and goal, adjust font, size and spacing in a live preview, and set a target pace.
   <!-- ![Onboarding step with typography controls and a live preview](docs/assets/screenshots/03-onboarding.png) -->
   <!-- *Reading-comfort settings with a live preview.* -->
4. **Dashboard.** See the next step, recent readings and a baseline tile per language.
   <!-- ![Dashboard with a next-step card and baseline tiles](docs/assets/screenshots/04-dashboard.png) -->
   <!-- *The dashboard suggests calibrating first.* -->
5. **Calibrate.** Read 3 passages in one language at your normal pace and answer the questions after each.
   <!-- ![Calibration page showing progress for one language](docs/assets/screenshots/05-calibrate.png) -->
   <!-- *Calibration progress for one language.* -->
6. **Choose a passage**, a language and a mode (paragraph or RSVP).
   <!-- ![Passage picker with language and mode choices](docs/assets/screenshots/06-passage-picker.png) -->
   <!-- *The passage picker.* -->
7. **Read in paragraph mode.** The text stays hidden until Start; Pause stops the timer.
   <!-- ![Paragraph reader in focus mode](docs/assets/screenshots/07-paragraph-reading.png) -->
   <!-- *Paragraph reading in focus mode.* -->
8. **Or read in RSVP mode**, one word at a time at the pace you set.
   <!-- ![RSVP reader showing a single word](docs/assets/screenshots/08-rsvp-reading.png) -->
   <!-- *RSVP shows one word at a time.* -->
9. **Translate a sentence (optional).** The reading is then marked assisted and kept out of the baseline.
   <!-- ![Translate panel with one sentence translated](docs/assets/screenshots/09-translate.png) -->
   <!-- *Sentence translation into the support language.* -->
10. **Quiz.** Answer the questions one at a time.
    <!-- ![Quiz question with four options](docs/assets/screenshots/10-quiz.png) -->
    <!-- *One multiple-choice question at a time.* -->
11. **Result.** WPM, accuracy, Effective WPM and the change against your baseline.
    <!-- ![Quiz result with WPM, accuracy and Effective WPM](docs/assets/screenshots/11-result.png) -->
    <!-- *The result compared with the baseline.* -->
12. **Listen and AI-drafted questions** on the result screen.
    <!-- ![Listen control and AI-drafted questions labelled UNREVIEWED](docs/assets/screenshots/12-listen-and-drafts.png) -->
    <!-- *Listening, and AI-drafted questions checked by Prism.* -->
13. **Active learning.** Choose reverse outline, analogy or recall; type or speak the answer.
    <!-- ![Activity choice with outline, analogy and recall](docs/assets/screenshots/13-activities.png) -->
    <!-- *The three activities.* -->
14. **Feedback** beside your original answer, with passage quotes and no score.
    <!-- ![Feedback view with strengths, missing ideas and passage quotes](docs/assets/screenshots/14-feedback.png) -->
    <!-- *Grounded feedback.* -->
15. **Oral reading.** Read the passage aloud and get oral WPM with matched, skipped and substituted word counts.
    <!-- ![Oral reading result with oral WPM and word counts](docs/assets/screenshots/15-oral-reading.png) -->
    <!-- *Oral reading result.* -->

A 20-second silent demo of the first steps (no AI step): [docs/demo/oryva-demo.webm](docs/demo/oryva-demo.webm). How it was recorded: [docs/demo/context.md](docs/demo/context.md).

## Sarvam integrations

| Product | Model | Where it is used | Why | Status |
|---|---|---|---|---|
| Token Factory chat | `sarvam-105b` | Active-learning feedback and key ideas (`evaluation.py`); question drafting (`generation_pipeline.py`) | Covers all 11 languages (owner probe, 2026-12-26, [ADR-006](docs/adr/ADR-006-multilingual-generation.md)) | Tested against mocks. The owner reports live runs of `verify_sarvam.py` and `verify_sarvam_languages.py` on 2026-12-26 ([scripts/context.md](scripts/context.md)); no report in `eval/results/` |
| Dictate | No model ID set by Oryva (`POST /v2/dictate`) | Spoken answers in active learning (`dictate_client.py`) | Short clips (30 s or less) turned into editable text in the passage language | Tested against mocks |
| Bulbul | `bulbul:v4-flash` | Listen to a passage or to feedback (`tts_client.py`) | Read-aloud support; kept apart from silent-reading metrics | Tested against mocks |
| Mayura | `mayura:v1` | Translate a sentence or the feedback (`translate_client.py`) | Help in a support language; the reading is marked assisted | Tested against mocks |
| Saaras batch | `saaras:v4`, verbatim | Oral reading of a whole passage (`stt_client.py`) | Verbatim transcript for word alignment and oral WPM | Tested against mocks |
| Prism | `sarvam-prism` | Answerability check on drafted questions; screen of reader answers before feedback (`decisions_client.py`, `screening.py`) | Calibrated yes/no judgement | Tested against mocks |
| Open-weight models | `glm5.3-flash`, `deepseekv4.1-flash-1214` | Second question-drafting models (`model_registry.py`) | Comparison with `sarvam-105b` once evaluated | Off for every language (`enabled_languages` is empty) until `eval/run_eval.py --model` passes |
| Content Studio Dubbing | TODO (owner: model or product version) | Demo video only; not an app feature, no code in this repository | Voice-over for the demo video | Not part of the app. Use reported by the owner; not verifiable from the repository |

Prices, limits and decisions: [ADR-008](docs/adr/ADR-008-sarvam-products.md) and [ADR-001](docs/adr/ADR-001-sarvam-integration.md).

## Installation

Prerequisites: Python 3.10+ and Node.js 20+. Full steps: [SETUP.md](SETUP.md).

```bash
git clone https://github.com/Santhosh-p653/oryva.git
cd oryva
cp .env.example .env      # then add your own Sarvam key. Never commit it.
```

Backend (port 8000) and frontend (port 3000) commands are in [SETUP.md](SETUP.md).

## Environment variables

From [.env.example](.env.example):

| Variable | Purpose |
|---|---|
| `SARVAM_API_KEY` | Sarvam key. Optional; without it AI features report "not configured" |
| `NEXT_PUBLIC_SITE_URL` | Public site URL for canonical links, Open Graph and the sitemap. Read by Next.js at build time from the environment or `frontend/.env.local`. Default `http://localhost:3000` |

The backend also reads these (`backend/app/config.py`): `ORYVA_DATABASE_URL`, `ORYVA_ALLOWED_ORIGINS` (default `http://localhost:3000`), `ORYVA_COOKIE_SECURE` (default `false`), `ORYVA_SESSION_DAYS` (default 14), `ORYVA_AI_DAILY_BUDGET_INR` (default 5), `ORYVA_AUDIO_CACHE_DIR`. The frontend reads `ORYVA_BACKEND_URL` (default `http://localhost:8000`).

## Deployment

The [deploy/](deploy/context.md) folder holds `docker-compose.yml` and `.env.example` for running the images that `.github/workflows/docker.yml` publishes to GHCR. Steps: [docs/deployment.md](docs/deployment.md). The workflows, Dockerfiles and compose file are written but have not been run yet.

## Testing

```bash
cd backend && python -m pytest -q        # offline, no network calls
cd frontend && npm test                  # vitest --run
cd frontend && npm run typecheck         # tsc --noEmit
python eval/run_eval.py                  # offline question checks, from the repo root
```

Latest recorded results (not re-run for this README):

| Suite | Date | Result | Source |
|---|---|---|---|
| Backend, full suite | 2026-12-26 | 351 passed, 1 failed (`test_content_file_is_valid`, later fixed) | [backend/tests/context.md](backend/tests/context.md) |
| Backend, `test_ai_products.py` and `test_verify_products.py` | 2026-12-27 | 29 passed, 1 failed (token count in an owner-script test) | [backend/tests/context.md](backend/tests/context.md) |
| Frontend, vitest | 2026-12-26 | 77 passed; `aiProducts.test.tsx` added later, not yet run | [frontend/context.md](frontend/context.md) |
| Frontend, `tsc --noEmit` | 2026-12-26 | Clean | [frontend/context.md](frontend/context.md) |
| `eval/run_eval.py` gold set | 2026-12-26 | 30/30 | [docs/implementation-plan.md](docs/implementation-plan.md) |

The full backend suite has not been re-run since 2026-12-26.

## Known limitations

- No document upload and no paste-your-own-text. Only the 33 curated passages can be read.
- No analytics page.
- Phases 6 (guided pace) and 7 (analytics and personalization) are not started.
- The open-weight models are off for every language.
- The 27 passages in the nine newer languages were written for Oryva and are marked `reviewed` at the owner's request, but no native speaker has checked them ([content/curated/context.md](content/curated/context.md)).
- No Sarvam product is verified live: `eval/results/` has no report.
- Rate limits are in memory and per process; run one backend replica only.

## Try it in 3 minutes

1. Start the backend and frontend as in [SETUP.md](SETUP.md). No key is needed for steps 2 to 5.
2. Open http://localhost:3000, register with any email, and finish onboarding.
3. On the dashboard, choose to calibrate one language and read the first passage at your normal pace.
4. Answer its 4 questions and look at WPM, accuracy and Effective WPM.
5. Choose **Read**, pick a passage in RSVP mode and compare the result.
6. With a key in `.env`, open the activities after a quiz result and try a recall answer to see grounded feedback. This calls Sarvam and uses credit.

## License and author

Licensed under the [Apache License 2.0](LICENSE).

Built by **Santhosh P** ([GitHub](https://github.com/Santhosh-p653), santhosh11042007@gmail.com). Rules for AI coding agents: [AGENTS.md](AGENTS.md).
