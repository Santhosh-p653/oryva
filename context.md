# Oryva

Purpose: Oryva trains readers to read faster while keeping comprehension, using WPM, MCQ accuracy and Effective WPM against a personal baseline per language, in English and 10 Indian languages. AI features use Sarvam.
Stack: Next.js frontend, FastAPI backend, SQLite via SQLAlchemy.
Status: Phases 1 to 3 built (no AI). Phase 4 (question generation), Phase 5 (active learning, Dictate) and the ADR-008 products (Bulbul, Mayura, Saaras batch, Prism, open-weight models) built and tested against mocks; none verified live (no report in `eval/results/`). Phases 6 and 7 not started. Test results with dates: `README.md`, "Testing". Phase status: `docs/implementation-plan.md`.
Last updated: 2026-12-27.

## Folder map

- `AGENTS.md`: rules for coding agents.
- `README.md`: project summary, features with status, Sarvam integrations, install, test results, limitations.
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
- `scripts/`: `check_env.py`, `verify_sarvam.py`, `verify_sarvam_languages.py`, `verify_sarvam_dictate.py`, `demo_server.py`.
- `.kiro/`: Kiro specs and settings.
- `content/curated/`: public-domain reading passages from Internet Archive, with sources, and their comprehension questions.
- `eval/`: offline question-quality checks (`run_eval.py`, `dataset/v1/`).
- Planned, not implemented: `backend/app/modules/`.

## Reading order

`README.md`, `docs/idea.md`, `docs/problem.md`, `docs/architecture.md`, `docs/high-level-design.md`, `docs/low-level-design.md`, `docs/implementation-plan.md`, then `AGENTS.md`.

## Rules

Every folder has one `context.md`. See `AGENTS.md`.
