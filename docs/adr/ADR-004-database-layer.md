# ADR-004: Database layer

Status: Accepted (Phase 1). Date: 2026-12-25.

## Decision

- SQLite for development and early use, through SQLAlchemy 2 (typed `Mapped` models) and Alembic migrations.
- Keep PostgreSQL compatibility: no SQLite-only SQL, string UUID primary keys, timezone-aware `DateTime` columns, migrations with `render_as_batch=True` so `ALTER` works on SQLite.
- All access goes through `backend/app/repository.py`. Queries are built with SQLAlchemy, never string-formatted.
- The database URL comes from `ORYVA_DATABASE_URL`, defaulting to `backend/oryva.db` (git-ignored).

## Consequences

- Switching to PostgreSQL later needs a driver and a URL change, plus a migration test run.
- SQLite returns naive datetimes; the repository treats them as UTC.
