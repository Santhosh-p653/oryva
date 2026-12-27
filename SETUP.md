# Setup

Latest recorded test results are listed in the [README](README.md#testing).

## Prerequisites

- Python 3.10+ (CI uses 3.13)
- Node.js 20+ (CI uses 22) and npm
- Git

## 1. API key

Copy `.env.example` to `.env` in the repo root and put your key after `SARVAM_API_KEY=`. Edit the file yourself. Never paste the key into chat, issues, commits or screenshots. `.env` is git-ignored. The app starts without a key; only the AI features (active-learning feedback, Dictate, listening, translation, oral reading, AI-drafted questions) report "not configured".

Check it (prints only `configured` or `missing`):

```bash
python scripts/check_env.py
```

Optional live checks, run by the owner only. Each asks before sending, has its own call and rupee cap, and uses credit (`AGENTS.md` rule 6):

```bash
python scripts/verify_sarvam.py                  # chat; flags: --open-weight, --prism, --tts, --stt WAV, --translate
python scripts/verify_sarvam_languages.py        # sarvam-105b per language
python scripts/verify_sarvam_dictate.py          # Dictate with one short WAV clip
```

## 2. Backend (FastAPI + SQLite)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1            # macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cd backend
alembic upgrade head                  # creates or updates backend/oryva.db; run again after pulling new migrations
uvicorn app.main:get_app --factory --reload --port 8000
```

Migrations: `0001_initial` to `0007_support_language`, listed in [backend/migrations/versions/context.md](backend/migrations/versions/context.md). If you skip `alembic upgrade head` after pulling, the backend fails on startup because new tables or columns are missing.

On startup the backend loads `content/curated/passages.json` and `content/curated/questions.json` into the database. It stops with an error if a question refers to an unknown passage or has an invalid answer.

Tests (offline, no network calls). The full suite takes a few minutes, mostly argon2 password hashing:

```bash
cd backend
python -m pytest -q                              # everything
python -m pytest -q tests/test_quiz.py           # one file
python -m pytest -q -k "calibration"             # tests whose name matches
```

Question checks (offline, from the repo root): `python eval/run_eval.py`.

Optional environment variables (`backend/app/config.py`): `ORYVA_DATABASE_URL`, `ORYVA_ALLOWED_ORIGINS` (default `http://localhost:3000`), `ORYVA_COOKIE_SECURE` (`true` in production), `ORYVA_SESSION_DAYS` (default 14), `ORYVA_AI_DAILY_BUDGET_INR` (default 5), `ORYVA_AUDIO_CACHE_DIR` (default `backend/data/audio_cache`).

## 3. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000 (Turbopack), forwards /api to the backend on port 8000
npm test             # vitest --run
npx vitest --run src/components/quiz.test.tsx   # one file
npm run typecheck    # tsc --noEmit
npm run build        # production build
```

Set `ORYVA_BACKEND_URL` if the backend is not on `http://localhost:8000`. Set `NEXT_PUBLIC_SITE_URL` (environment or `frontend/.env.local`) for the public URL used in metadata and the sitemap.

## 4. Try it

1. Start the backend and frontend as above.
2. Open http://localhost:3000, register, and finish onboarding.
3. **Calibrate:** from the dashboard, calibrate a language. Read 3 passages at your normal pace and answer the questions after each. The baseline appears on the dashboard.
4. **Practice:** choose **Read**, pick a language, a mode and a passage. After reading, answer the questions to see WPM, accuracy, Effective WPM and, for paragraph practice without translation, the change against your baseline.
5. **AI features (key needed, uses credit):** from a quiz result, open the activities for reverse outline, analogy or recall. On the result screen you can also listen to the passage or draft extra questions.

## 5. Deployment

See [docs/deployment.md](docs/deployment.md) and [deploy/context.md](deploy/context.md).
