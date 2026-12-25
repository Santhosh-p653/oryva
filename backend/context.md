# backend
Purpose: FastAPI backend with SQLite storage.
Contents: `app/` (code), `tests/` (pytest), `migrations/` (Alembic), `alembic.ini`, `pytest.ini`.
Layout: `app/main.py` builds the app; `config.py` reads settings and the key; `db.py`, `models.py`, `repository.py` handle data; `security.py` handles passwords, tokens, rate limits; `schemas.py` validates requests.
Run: `uvicorn app.main:get_app --factory --reload --port 8000` from `backend/`.
Test: `python -m pytest -q` from `backend/`. Tests are offline. Status: not yet run.
Dependencies: see `AGENTS.md` rule 5.
Depends on: root `.env` (optional).
Used by: `frontend/` through `/api`.
Rules: Only `app/config.py` reads `SARVAM_API_KEY`. Only `app/ai/sarvam/` (planned) calls Sarvam.
Status: In progress (Phase 1).
Last updated: 2026-12-25, Phase 1.
