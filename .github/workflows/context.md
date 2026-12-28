# .github/workflows
Purpose: GitHub Actions workflows.
Contents:
- `fast-ci.yml`: runs only backend pytest files and frontend `vitest --changed` tests affected by a PR or non-main branch push.
- `full-ci.yml`: wrapper that calls `ci.yml` for the full offline backend + frontend test suites, migrations, typecheck, and build.
- `ci.yml`: single source of truth for the full offline test suite (`workflow_call` / `workflow_dispatch`).
- `docker.yml`: builds backend and frontend images and pushes them to GHCR on `main` / `master`. Pull requests touching image files only test the build.
- `release-video.yml`: manual-only (`workflow_dispatch` / `workflow_call`) pipeline that records an ~80-second 1080p Playwright walkthrough, encodes MP4 + `.srt`, synthesizes English and Tamil Bulbul TTS voiceovers when `SARVAM_API_KEY` is configured, and uploads artifacts.
- `screenshots.yml`: captures one desktop screenshot (1440×900) per module into `docs/screenshots/`, uploads artifacts, and commits PNGs back on manual branch dispatch (`[skip ci]`).
Depends on: `backend/Dockerfile`, `frontend/Dockerfile`, `backend/requirements*.txt`, `frontend/package-lock.json`, `scripts/narrate_release_video.py`.
Used by: GitHub.
Rules: Tags, permissions, and live Lightsail deployment details live in `docs/deployment.md`. (`lightsail-deploy.yml` was removed in `v6` so tag pushes do not interfere with the live server.)
Status: Updated 2026-12-28 (`v6`).
Last updated: 2026-12-28.
