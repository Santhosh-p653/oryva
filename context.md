# Oryva

Purpose: Oryva trains readers to read faster while keeping comprehension, using WPM, MCQ accuracy and Effective WPM against a personal baseline, in English and Tamil. AI features will use Sarvam.
Stack: Next.js frontend, FastAPI backend, SQLite via SQLAlchemy.
Status: Phases 1 to 3 built: auth, onboarding and settings; reading engine (paragraph and RSVP, WPM); comprehension quizzes, Effective WPM and per-language baseline calibration. Backend 145 of 145 tests pass; frontend 54 of 54 pass. The Sarvam client is built, mock-tested and confirmed once against the real API; no feature calls it yet (Phase 4: Token Factory `sarvam-105b`; Phase 5: Dictate). Open items are listed under "Deferred" in `docs/implementation-plan.md`.
Last updated: 2026-12-25, Phase 3.

## Folder map

- `AGENTS.md`: rules for coding agents.
- `README.md`: project summary.
- `SETUP.md`: install, run and test commands.
- `LICENSE`: Apache-2.0.
- `.env.example`: key template. `.env` is local and git-ignored.
- `.gitignore`: ignored files.
- `docs/`: problem, idea, architecture, designs, schema, design and UI guides, plan, ADRs.
- `backend/`: FastAPI app, tests, migrations.
- `frontend/`: Next.js app.
- `.github/`: GitHub Actions for tests and for building images on GHCR.
- `.dockerignore`: keeps secrets, databases and local folders out of images.
- `deploy/`: compose file and variables for running the published images. See `docs/deployment.md`.
- `scripts/`: `check_env.py`, `verify_sarvam.py`, `verify_sarvam_languages.py`.
- `content/curated/`: public-domain reading passages from Internet Archive, with sources, and their comprehension questions.
- `eval/`: offline question-quality checks (`run_eval.py`, `dataset/v1/`).
- Planned, not implemented: `backend/app/modules/`.

## Reading order

`README.md`, `docs/idea.md`, `docs/problem.md`, `docs/architecture.md`, `docs/high-level-design.md`, `docs/low-level-design.md`, `docs/implementation-plan.md`, then `AGENTS.md`.

## Rules

Every folder has one `context.md`. See `AGENTS.md`.
