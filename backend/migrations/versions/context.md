# backend/migrations/versions
Purpose: Migration scripts.
Contents:
- `0001_initial.py`: creates `users`, `user_settings`, `auth_sessions`.
- `0002_reading.py`: creates `passages` and `reading_sessions`.
- `0003_quiz_baseline.py`: adds `reading_sessions.purpose`, creates `questions`, `quiz_attempts`, `baselines`.
- `0004_question_explanation.py`: adds nullable `questions.explanation`.
Depends on: Alembic.
Used by: `alembic upgrade head`.
Rules: Never edit an applied migration; add a new one. The Phase 5 spec plans a migration named `0004_active_learning`; it now has to be `0005`.
Status: Up to date through Phase 3 plus `0004`.
Last updated: 2026-12-26.
