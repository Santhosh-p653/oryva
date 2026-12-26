# High-Level Design

> Draft.
> Scope: components, data flow and AI call flow, meaning what talks to what and in what order.
> Not here: diagrams and metric definitions (see `architecture.md`), interfaces and algorithms (see `low-level-design.md`).

## Components

| Component | Responsibility | Phase |
|---|---|---|
| frontend (Next.js) | Auth, onboarding, settings, reading (paragraph, RSVP), quiz, results, calibration, baselines on the dashboard, active-learning activities | 1 to 5 |
| backend/app/main.py | FastAPI app: `/health`, auth, settings, passages, reading sessions, quizzes, baselines, calibration | 1 to 3 |
| backend/app/models.py, repository.py | SQLite via SQLAlchemy: users, settings, sessions, passages, reading sessions, questions, quiz attempts, baselines | 1 to 3 |
| backend/app/text_metrics.py | Word counting and WPM (ADR-002). Takes the place of the planned `reading_engine` module | 2 |
| backend/app/quiz.py | Scoring, Effective WPM, baseline (ADR-005). Takes the place of the planned `comprehension_engine` module for curated questions | 3 |
| backend/app/content.py | Loads and validates curated passages and questions on startup | 2, 3 |
| backend/app/languages | Language registry (11 verified for chat), output validation, Dictate language codes (ADR-006, ADR-007) | 4, 5 |
| backend/app/active_learning | Reverse outline, analogy, recall; key ideas; attempts and evaluation; own router (ADR-007) | 5 |
| frontend `/activities/[sessionId]` | Activity hub, voice input, structured feedback | 5 |
| backend/app/modules/cognitive_training | Training exercises | TODO |
| backend/app/modules/analytics | Computes and stores metrics | TODO |
| backend/app/modules/personalization | Adapts difficulty and exercises | TODO |
| backend/app/ai/sarvam | Only gateway to Sarvam: chat client, question generation, evaluation (`sarvam-105b`), Dictate client | 0; used from 4 |
| backend/app/config.py | Reads configuration and the key | 0 |
| eval | Offline quality checks for curated and generated questions | 0 |
| content/curated | Public-domain passages and hand-written questions | 2, 3 |

Built so far: everything marked with a phase number above. `cognitive_training`, `analytics` and `personalization` are planned, not implemented.

## Request flow

The browser talks only to Next.js. Next.js forwards `/api/*` to FastAPI (`next.config.mjs` rewrite), so the session cookie stays first-party. FastAPI checks the `Origin` header on state-changing requests and the session cookie on every protected route. See `adr/ADR-003-sessions-and-csrf.md`.

## Data flow (built in Phases 2 and 3)

1. The reader picks a passage (curated, from `content/curated`) and a mode, or follows the calibration flow.
2. The backend starts a reading session (`practice` or `calibration`). The browser measures active time, pausing on Pause and when the tab is hidden.
3. On finish, the backend checks the time and stores WPM (ADR-002).
4. The quiz serves the passage's questions without answers. The backend scores them, stores accuracy and Effective WPM, and returns the answer key (ADR-005).
5. For calibration readings, the backend recalculates the baseline for that language once 3 passages are done. For paragraph practice, it returns the change against the baseline.

6. After a finished reading, the reader can open the activities (Phase 5): write or speak a reverse outline, an analogy or a recall answer, check the text, and submit. The backend saves the answer, then asks `sarvam-105b` for feedback grounded in the passage. Diagram and rules: [architecture.md](architecture.md#voice-and-evaluation-flow-phase-5), [ADR-007](adr/ADR-007-active-learning-evaluation.md).

Planned: `analytics` (progress over time) and `personalization` (next passage and exercise) in Phase 7.

## AI call flow

Modules that need AI (question generation, active-learning evaluation, voice input, later personalization) call `ai/sarvam`. That module obtains the key through `config.py`, calls Sarvam with a timeout, retries on failure and validates the response. Without a key, AI features raise `AINotConfiguredError`; the rest of the app keeps working.
