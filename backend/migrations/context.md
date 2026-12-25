# backend/migrations
Purpose: Alembic migration environment.
Contents: `env.py` (reads the URL from config or the caller), `script.py.mako` (template), `versions/`.
Depends on: `app.models`, `app.config`, `app.db`.
Used by: `alembic upgrade head`, `tests/test_db.py`.
Rules: One migration per schema change. Keep PostgreSQL-compatible.
Status: In progress (Phase 1).
Last updated: 2026-12-25, Phase 1.
