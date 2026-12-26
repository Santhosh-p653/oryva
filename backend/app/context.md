# backend/app
Purpose: Application code.
Contents:
- `config.py`: key loading (`SecretStr`, `Settings`, `AINotConfiguredError`, log redaction) and `AppConfig`.
- `main.py`: `create_app()`; routes `/health`, `/api/auth/*`, `/api/settings`, `/api/passages` (and `/questions`), `/api/reading-sessions` (and `/finish`, `/quiz`), `/api/baselines`, `/api/calibration/{language}`; CORS and Origin check. Syncs curated passages and questions on startup.
- `db.py`: engine and session factory.
- `models.py`: `User`, `UserSettings`, `AuthSession`, `Passage`, `ReadingSession`, `Question`, `QuizAttempt`, `Baseline`.
- `text_metrics.py`: ADR-002 word count, Tamil letter count, grapheme count for other Indic scripts (`regex`), WPM.
- `quiz.py`: ADR-005 scoring, Effective WPM, baseline (pure functions).
- `content.py`: loads and validates `content/curated/passages.json` and `questions.json`.
- `repository.py`: data access.
- `schemas.py`: Pydantic request and response models.
- `security.py`: argon2 hashing, session tokens, `RateLimiter`.
- `languages/`: language registry and output validation. See its `context.md`.
- `ai/`: AI integrations. See its `context.md`.
Planned, not implemented: `modules/` (Phases 2 to 7).
Depends on: packages in `AGENTS.md` rule 5, plus `sarvamai` (approved by the user; not yet in the rule 5 list).
Used by: `backend/tests`, `scripts/check_env.py`, `scripts/verify_sarvam.py`, `scripts/verify_sarvam_languages.py`, `migrations/`.
Rules: No secrets in responses or logs.
Status: In progress (Phase 3).
Last updated: 2026-12-25, Phase 3.
