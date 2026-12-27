# backend/migrations/versions
Purpose: Migration scripts.
Contents:
- `0001_initial.py`: creates `users`, `user_settings`, `auth_sessions`.
- `0002_reading.py`: creates `passages` and `reading_sessions`.
- `0003_quiz_baseline.py`: adds `reading_sessions.purpose`, creates `questions`, `quiz_attempts`, `baselines`.
- `0004_question_explanation.py`: adds nullable `questions.explanation`.
- `0005_active_learning.py`: creates `passage_key_ideas` and `activity_attempts` (Phase 5).
- `0006_ai_products.py`: creates `ai_usage`, `listening_sessions`, `oral_readings`; adds `questions.model` and `questions.prompt_version`.
- `0007_support_language.py`: adds `user_settings.support_language` and `reading_sessions.assisted`; creates `translation_cache`.
Depends on: Alembic.
Used by: `alembic upgrade head`, `scripts/demo_server.py`.
Rules: Never edit an applied migration; add a new one.
Status: Up to date through `0007`.
Last updated: 2026-12-27.
