# .github/workflows
Purpose: GitHub Actions workflows.
Contents:
- `ci.yml`: backend tests (`alembic upgrade head`, `pytest`) and frontend checks (`typecheck`, `vitest`, `next build`). Runs on pull requests, on pushes to other branches, and when called by `docker.yml`.
- `docker.yml`: runs `ci.yml`, then builds the backend and frontend images and pushes them to GHCR from `main`, `master` and `v*` tags. Pull requests that touch image files only test the build.
- `release-video.yml`: records a real 1080p Playwright walkthrough on `v*` tags (or `workflow_dispatch`), encodes MP4 + soft English `.srt` captions into `videos/output/`, optionally dubs into Tamil via Sarvam Dubbing API when `SARVAM_API_KEY` is configured and opted in, uploads artifacts, and attaches assets to the GitHub Release. See `docs/release-video.md`.
Depends on: `backend/Dockerfile`, `frontend/Dockerfile`, `backend/requirements*.txt`, `frontend/package-lock.json`.
Used by: GitHub.
Rules: Tags, permissions and the deploy steps are described in `docs/deployment.md`.
Status: Written, not yet run on GitHub.
Last updated: 2026-12-27.
