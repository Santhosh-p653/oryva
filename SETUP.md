# Setup

> Status (2026-12-25): backend 111 of 112 tests pass (one Sarvam log test fails, see `docs/implementation-plan.md`). Frontend 44 of 44 pass and `tsc --noEmit` is clean.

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
pip install python-dotenv pytest pytest-asyncio respx fastapi uvicorn "pydantic[email]" sqlalchemy alembic httpx argon2-cffi sarvamai==0.1.52
cd backend
alembic upgrade head                  # creates or updates backend/oryva.db (run again after pulling new migrations)
uvicorn app.main:get_app --factory --reload --port 8000
```

On startup the backend loads the passages in `content/curated/passages.json` into the database.

Tests (offline, no network calls). The full suite takes about 3 minutes, mostly argon2 password hashing:

```bash
cd backend
python -m pytest -q                              # everything
python -m pytest -q tests/test_reading.py        # one file
python -m pytest -q -k "rsvp"                    # tests whose name matches
```

Optional environment variables: `ORYVA_DATABASE_URL`, `ORYVA_ALLOWED_ORIGINS` (default `http://localhost:3000`), `ORYVA_COOKIE_SECURE` (`true` in production), `ORYVA_SESSION_DAYS` (default 14).

## 3. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000, forwards /api to the backend on port 8000
npm test             # vitest --run (all frontend tests, about 1 to 3 minutes)
npx vitest --run src/components/reading.test.tsx   # one file
npm run typecheck    # tsc --noEmit
npm run build        # production build
```

## 4. Try the reading engine

1. Start the backend and frontend as above.
2. Open http://localhost:3000, register, and finish onboarding.
3. On the dashboard, choose **Start reading**, pick a language and mode, then a passage.

Set `ORYVA_BACKEND_URL` if the backend is not on `http://localhost:8000`.
