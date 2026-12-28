# .github/workflows
Purpose: GitHub Actions workflows.
Contents:
- `fast-ci.yml`: runs only backend pytest files and frontend `vitest --changed` tests affected by a PR or non-main branch push.
- `full-ci.yml`: wrapper that calls `ci.yml` for the full offline backend + frontend test suites, migrations, typecheck, and build.
- `ci.yml`: single source of truth for the full offline test suite (`workflow_call` / `workflow_dispatch`).
- `docker.yml`: builds backend and frontend images and pushes them to GHCR (`main`, `master`, or called by `lightsail-deploy.yml` with `skip_ci: true`). Pull requests touching image files only test the build.
- `release-video.yml`: records an ~80-second 1080p Playwright walkthrough covering all Oryva modules, encodes MP4 + `.srt`, synthesizes English and Tamil Bulbul TTS voiceovers when `SARVAM_API_KEY` is configured, uploads artifacts, and attaches assets to the GitHub Release (`workflow_call` / `workflow_dispatch`).
- `lightsail-deploy.yml`: tag-release orchestrator (`v*` tags or `workflow_dispatch`). Runs `full-ci.yml`, then `docker.yml` and `release-video.yml`, and deploys to AWS Lightsail via `scripts/deploy_lightsail.sh` **only after** all three succeed.
- `screenshots.yml`: captures one desktop screenshot (1440×900) per module into `docs/screenshots/`, uploads artifacts, and commits PNGs back on manual branch dispatch (`[skip ci]`).
Depends on: `backend/Dockerfile`, `frontend/Dockerfile`, `backend/requirements*.txt`, `frontend/package-lock.json`, `scripts/deploy_lightsail.sh`, `scripts/narrate_release_video.py`.
Used by: GitHub.
Rules: Tags, permissions, required secrets, and deploy steps live in `docs/deployment.md`.
Status: Updated 2026-12-28 with Fast CI, Full CI, Lightsail deploy, screenshots, and ~80s release video orchestration.
Last updated: 2026-12-28.
