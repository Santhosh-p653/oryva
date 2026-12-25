# Setup

> Status: the backend and frontend test suites have **not been run yet**. Fixing and running them is the next task before the `v1.0` tag.

## Prerequisites

- Python 3.10+ (developed on 3.13)
- Node.js 20+ (developed on 24) and npm
- Git

## 1. API key

Copy `.env.example` to `.env` in the repo root and put your key after `SARVAM_API_KEY=`. Edit the file yourself. Never paste the key into chat, issues, commits or screenshots. `.env` is git-ignored. The app starts without a key; only AI features report "not configured".

Check it (prints only `configured` or `missing`):

```bash
python scripts/check_env.py
```

## 2. Backend (FastAPI + SQLite)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1            # macOS/Linux: source .venv/bin/activate
pip install python-dotenv pytest pytest-asyncio respx fastapi uvicorn "pydantic[email]" sqlalchemy alembic httpx argon2-cffi
cd backend
alembic upgrade head                  # creates backend/oryva.db
uvicorn app.main:get_app --factory --reload --port 8000
```

Tests (offline, no network calls):

```bash
cd backend
python -m pytest -q
```

Optional environment variables: `ORYVA_DATABASE_URL`, `ORYVA_ALLOWED_ORIGINS` (default `http://localhost:3000`), `ORYVA_COOKIE_SECURE` (`true` in production), `ORYVA_SESSION_DAYS` (default 14).

## 3. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000, forwards /api to the backend on port 8000
npm test             # vitest --run
npm run typecheck
```

Set `ORYVA_BACKEND_URL` if the backend is not on `http://localhost:8000`.
