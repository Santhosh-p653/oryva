# .github/workflows
Purpose: GitHub Actions workflows.
Contents:
- `ci.yml`: backend tests (`alembic upgrade head`, `pytest`) and frontend checks (`typecheck`, `vitest`, `next build`). Runs on pull requests, on pushes to other branches, and when called by `docker.yml`.
- `docker.yml`: runs `ci.yml`, then builds the backend and frontend images and pushes them to GHCR from `main`, `master` and `v*` tags. Pull requests that touch image files only test the build.
Depends on: `backend/Dockerfile`, `frontend/Dockerfile`, `backend/requirements*.txt`, `frontend/package-lock.json`.
Used by: GitHub.
Rules: Tags, permissions and the deploy steps are described in `docs/deployment.md`.
Status: Written, not yet run on GitHub.
Last updated: 2026-12-27.
