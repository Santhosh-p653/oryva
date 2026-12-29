# Deployment

Status (2026-12-29, `v7`): **Live over HTTPS on AWS Lightsail (`ap-south-1` Mumbai)** at **[https://oryva.duckdns.org](https://oryva.duckdns.org)** via DuckDNS + Caddy (`HTTP 200 OK` verified on `/`, `/news`, `/library`, `/privacy`, `/robots.txt`, `/sitemap.xml`, and `/api/news/daily` with 36 headlines / 0 failed feeds). GitHub Variable `ORYVA_SITE_URL` is set to `https://oryva.duckdns.org` so Docker builds bake the live HTTPS origin into canonical links, Open Graph, JSON-LD, `robots.txt`, and `sitemap.xml`. Live **Bulbul TTS** read-aloud is verified working via `ORYVA_AUDIO_CACHE_DIR=/data/audio_cache` (commit `8fed40a`).

## What the workflows do

- `.github/workflows/fast-ci.yml`: runs on pull requests and pushes to non-default branches. Diffs changed files against the base commit and runs only affected backend `pytest` files and frontend `vitest --changed` tests (plus `typecheck`). Falls back to the full suite when shared config/dependency/migration files change.
- `.github/workflows/full-ci.yml` / `.github/workflows/ci.yml`: single source of truth for the full offline test suite (`alembic upgrade head` on an empty database, `pytest`, `npm run typecheck`, `npm test`, `npm run build`). Zero secrets, zero Sarvam network calls.
- `.github/workflows/docker.yml`: on a push to `main` or `master`, builds two images and pushes them to GHCR. Pull requests touching image files only test the build.
- `.github/workflows/release-video.yml`: manual-only (`workflow_dispatch` / `workflow_call`) pipeline that records an ~80-second 1080p Playwright walkthrough, encodes MP4 + `.srt`, synthesizes English & Tamil Bulbul TTS voiceovers when `SARVAM_API_KEY` is configured, and uploads artifacts.
- `.github/workflows/screenshots.yml`: captures 10 per-module desktop screenshots (1440×900) into [`docs/screenshots/`](screenshots/README.md).
- *(Removed in `v6`, 2026-12-28: `lightsail-deploy.yml` was removed so tag pushes do not interfere with the live Lightsail instance. Updates are pulled manually via `cd ~/oryva/deploy && sudo docker compose pull && sudo docker compose up -d`.)*

## AWS Lightsail GitHub Actions Secrets

Putting AWS keys in your local `.env` does **not** expose them to GitHub Actions. Add **only these two secrets** in **GitHub → Settings → Secrets and variables → Actions**:

**Secrets (required):**
- `AWS_ACCESS_KEY_ID` — IAM access key with Lightsail permissions (`lightsail:GetInstance`, `lightsail:CreateInstances`, `lightsail:GetRegions`, `lightsail:GetBlueprints`, `lightsail:OpenInstancePublicPorts`, `lightsail:GetInstanceAccessDetails`).
- `AWS_SECRET_ACCESS_KEY` — matching IAM secret key.

**Secrets (optional):**
- `SARVAM_API_KEY` — enables Bulbul TTS narration in `release-video.yml`.

**Variables (all optional — auto-provisioned if omitted):**
- `AWS_REGION` — defaults to `ap-south-1`.
- `LIGHTSAIL_INSTANCE_NAME` — defaults to `oryva-prod` (created automatically on first deploy).
- `LIGHTSAIL_BUNDLE_ID` — defaults to `micro_3_0` (1 GB RAM + 2 GB swap).
- `ORYVA_PUBLIC_URL` — auto-derived as `http://<public-ip>:3000` when unset.
- `ORYVA_PORT` — defaults to `3000`.
- `ORYVA_COOKIE_SECURE` — auto-set to `true` for `https://`, `false` for `http://`.

`scripts/deploy_lightsail.sh` creates the Lightsail instance on first run if it doesn't exist, opens ports `22/80/443/3000`, installs Docker, uses ephemeral SSH credentials via `aws lightsail get-instance-access-details` (deleted on exit), writes the live URL into the GitHub Actions job summary, and preserves any existing `SARVAM_API_KEY` / Samvaad IDs already present in `~/oryva/.env` on the server.

Images (names are lowercased by the workflow):

- `ghcr.io/<owner>/<repo>/backend`
- `ghcr.io/<owner>/<repo>/frontend`

Tags: `latest` (default branch), `sha-<short>`, `<version>` and `<major>.<minor>` for `vX.Y.Z` tags, `pr-<n>` for pull requests (not pushed).

## One-time GitHub setup

1. Repository, Settings, Actions, General, Workflow permissions: allow read and write, so `GITHUB_TOKEN` can push packages. The workflow already requests `packages: write`.
2. After the first push, the packages are private. To pull them on a server, either make them public or create a token with `read:packages` and run `docker login ghcr.io` there.

## Run the images

On the server:

1. Copy `deploy/` to the server.
2. Copy `deploy/.env.example` to `deploy/.env` and set the values yourself. `ORYVA_PUBLIC_URL` must equal the URL users type in the browser, because the backend rejects state-changing requests from any other origin ([ADR-003](adr/ADR-003-sessions-and-csrf.md)). Set `ORYVA_COOKIE_SECURE=true` when serving over HTTPS. `SARVAM_API_KEY` is optional; without it AI features report "not configured".
3. `docker compose pull` then `docker compose up -d` in `deploy/`.

Update: change `ORYVA_IMAGE_TAG` (or keep `latest`), then run the same two commands. The backend applies migrations on every start.

## Design notes

- The backend listens only on the compose network. The frontend proxies `/api` to it, so the browser sees one origin and the session cookie stays first-party.
- The frontend bakes the proxy target into the build (`next.config.mjs` reads `ORYVA_BACKEND_URL` at build time). The workflow sets it to `http://backend:8000`, the compose service name. A different service name or host needs a rebuild with another `ORYVA_BACKEND_URL` build argument.
- The database is SQLite in the `oryva-data` volume at `/data/oryva.db`, and cached Bulbul TTS audio writes to `/data/audio_cache` (`ORYVA_AUDIO_CACHE_DIR=/data/audio_cache`, writable by the non-root `oryva` container user). Run one backend replica only. Rate limits and AI usage stats are in memory and per process (see "Known technical debt" in [implementation-plan.md](implementation-plan.md)).
- Behind the proxy every user can share one client address, which weakens the register rate limit. This is the existing known issue; deployment does not fix it.
- Back up the volume before upgrading when data matters.
- Put TLS in front of the frontend port (a reverse proxy or your platform's load balancer). The images do not terminate TLS.

## Free HTTPS with DuckDNS + Caddy (unlocks browser mic & Voice Agent)

Browser microphone features (**Dictate**, **Oral Reading**, **Samvaad Voice Agent**) require **HTTPS**.

- `oryva.duckdns.org` already resolves to `43.205.196.236` (`A` record verified 2026-12-28).
- Add these in `~/oryva/deploy/.env`:
  ```env
  ORYVA_DOMAIN=oryva.duckdns.org
  ORYVA_PUBLIC_URL=https://oryva.duckdns.org
  ORYVA_COOKIE_SECURE=true
  ```
- Launch with `sudo docker compose --profile https up -d`. Caddy automatically fetches and renews a Let's Encrypt TLS certificate.
- GitHub Variable `ORYVA_SITE_URL` is set to `https://oryva.duckdns.org` so Docker builds bake HTTPS into SEO metadata, `robots.txt`, and `sitemap.xml`.

## Build locally (optional)

Not needed; GitHub builds the images. The Dockerfiles use the repository root as build context: `docker build -f backend/Dockerfile .` and `docker build -f frontend/Dockerfile .`.
