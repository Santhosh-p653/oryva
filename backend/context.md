# backend
Purpose: FastAPI backend with SQLite storage.
Contents: `app/` (code), `tests/` (pytest), `migrations/` (Alembic), `alembic.ini`, `pytest.ini`, `requirements.txt` (runtime, pinned), `requirements-dev.txt` (adds test tools), `Dockerfile` (see `docs/deployment.md`).
Layout: `app/main.py` builds the app; `config.py` reads settings and the key; `db.py`, `models.py`, `repository.py` handle data; `security.py` handles passwords, tokens, rate limits; `schemas.py` validates requests.
Run: `uvicorn app.main:get_app --factory --reload --port 8000` from `backend/`.
Test: `python -m pytest -q` from `backend/`. Tests are offline. Status: see [`tests/context.md`](tests/context.md).
Local, not committed (`*.db` is ignored): `oryva.db` (development database), `oryva.db.bak` (backup).
Dependencies: see `AGENTS.md` rule 5.
Depends on: root `.env` (optional).
Used by: `frontend/` through `/api`.
Rules: Only `app/config.py` reads `SARVAM_API_KEY`. Only `app/ai/sarvam/` calls Sarvam.
Status: Phases 1 to 5 and the Sarvam product routes built.
Last updated: 2026-12-27.
