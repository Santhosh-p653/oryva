# Setup

> Status (2026-12-25, Phase 3): backend 145 of 145 tests pass. Frontend 54 of 54 pass, `tsc --noEmit` is clean and `next build` succeeds.

## Prerequisites

- Python 3.10+ (developed on 3.13)
- Node.js 20+ (developed on 24) and npm
- Git

## 1. API key

Copy `.env.example` to `.env` in the repo root and put your key after `SARVAM_API_KEY=`. Edit the file yourself. Never paste the key into chat, issues, commits or screenshots. `.env` is git-ignored. The app starts without a key; only AI features report "not configured". No feature calls Sarvam yet (Phase 4).

Check it (prints only `configured` or `missing`):

```bash
python scripts/check_env.py
```

Optional live check of the Sarvam layer (asks first, at most 2 requests, uses credit):

```bash
python scripts/verify_sarvam.py
```

## 2. Backend (FastAPI + SQLite)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1            # macOS/Linux: source .venv/bin/activate
pip install python-dotenv pytest pytest-asyncio respx fastapi uvicorn "pydantic[email]" sqlalchemy alembic httpx argon2-cffi regex sarvamai==0.1.52
cd backend
alembic upgrade head                  # creates or updates backend/oryva.db; run again after pulling new migrations
uvicorn app.main:get_app --factory --reload --port 8000
```

Migrations so far: `0001_initial` (users, settings, sessions), `0002_reading` (passages, reading sessions), `0003_quiz_baseline` (questions, quiz attempts, baselines), `0004_question_explanation` (nullable `questions.explanation`). If you skip `alembic upgrade head` after pulling, the backend fails on startup because the new tables are missing.

On startup the backend loads `content/curated/passages.json` and `content/curated/questions.json` into the database. It stops with an error if a question refers to an unknown passage or has an invalid answer.

Tests (offline, no network calls). The full suite takes about 2 to 3 minutes, mostly argon2 password hashing:

```bash
cd backend
python -m pytest -q                              # everything
python -m pytest -q tests/test_quiz.py           # one file (Phase 3)
python -m pytest -q -k "calibration"             # tests whose name matches
```

Optional environment variables: `ORYVA_DATABASE_URL`, `ORYVA_ALLOWED_ORIGINS` (default `http://localhost:3000`), `ORYVA_COOKIE_SECURE` (`true` in production), `ORYVA_SESSION_DAYS` (default 14).

## 3. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000, forwards /api to the backend on port 8000
npm test             # vitest --run (all frontend tests, about 1 to 3 minutes)
npx vitest --run src/components/quiz.test.tsx   # one file
npm run typecheck    # tsc --noEmit
npm run build        # production build
```

Set `ORYVA_BACKEND_URL` if the backend is not on `http://localhost:8000`.

## 4. Try it

1. Start the backend and frontend as above.
2. Open http://localhost:3000, register, and finish onboarding.
3. **Calibrate:** on the dashboard, under "Your baselines", choose **Calibrate English** (or Tamil). Read 3 passages at your normal pace and answer the questions after each. The baseline appears on the dashboard.
4. **Practice:** choose **Start reading**, pick a language, a mode and a passage. After reading, answer the questions to see WPM, comprehension, Effective WPM and, in paragraph mode, the change against your baseline.
