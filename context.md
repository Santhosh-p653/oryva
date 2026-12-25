# Oryva

Purpose: Oryva trains readers to read faster while keeping comprehension, using WPM, MCQ accuracy and Effective WPM against a personal baseline, in English and Tamil. AI features will use Sarvam.
Stack: Next.js frontend, FastAPI backend, SQLite via SQLAlchemy.
Status: Phase 1 code written (auth, onboarding, settings). Tests written but not yet run. No AI calls yet. See `docs/implementation-plan.md`.
Last updated: 2026-12-25, Phase 1.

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
- `scripts/`: `check_env.py`.
- Planned, not implemented: `eval/`, `content/curated/`, `backend/app/ai/sarvam/`, `backend/app/modules/`.

## Reading order

`README.md`, `docs/idea.md`, `docs/problem.md`, `docs/architecture.md`, `docs/high-level-design.md`, `docs/low-level-design.md`, `docs/implementation-plan.md`, then `AGENTS.md`.

## Rules

Every folder has one `context.md`. See `AGENTS.md`.
