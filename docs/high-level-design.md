# High-Level Design

> Draft.
> Scope: components, data flow and AI call flow, meaning what talks to what and in what order.
> Not here: diagrams and metric definitions (see `architecture.md`), interfaces and algorithms (see `low-level-design.md`).

## Components

| Component | Responsibility | Phase |
|---|---|---|
| frontend (Next.js) | Auth, onboarding, settings (built); reading, quiz, results (later) | 1 (partly) |
| backend/app/main.py | FastAPI app: `/health`, auth and settings API | 1 |
| backend/app/models.py, repository.py | SQLite via SQLAlchemy: users, settings, sessions | 1 |
| backend/app/modules/reading_engine | Presents passages, records reading time | TODO |
| backend/app/modules/comprehension_engine | Builds and scores MCQs | TODO |
| backend/app/modules/cognitive_training | Training exercises | TODO |
| backend/app/modules/analytics | Computes and stores metrics | TODO |
| backend/app/modules/personalization | Adapts difficulty and exercises | TODO |
| backend/app/ai/sarvam | Only gateway to Sarvam | TODO |
| backend/app/config.py | Reads configuration and the key | 0 |
| eval | Offline quality checks | TODO |
| content/curated | Hand-picked passages | TODO |

Built in v1.0: `config.py`, `main.py`, the database layer and the frontend auth, onboarding and settings screens. Everything else is planned, not implemented.

## Request flow (v1.0)

The browser talks only to Next.js. Next.js forwards `/api/*` to FastAPI (`next.config.mjs` rewrite), so the session cookie stays first-party. FastAPI checks the `Origin` header on state-changing requests and the session cookie on every protected route. See `adr/ADR-003-sessions-and-csrf.md`.

## Data flow

1. The reader picks a passage from `content/curated` (or an AI-generated one).
2. `reading_engine` serves it and records reading time.
3. `comprehension_engine` serves MCQs and scores answers.
4. `analytics` computes the metrics and stores them (see `schema.md`).
5. `personalization` reads the history and picks the next passage and exercise.

## AI call flow

Modules that need AI (question generation, personalization) call `ai/sarvam`. That module obtains the key through `config.py`, calls Sarvam with a timeout, retries on failure and validates the response. Without a key, AI features raise `AINotConfiguredError`; the rest of the app keeps working.
