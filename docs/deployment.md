# Deployment

Status (2026-12-27): workflows and Dockerfiles are written but have not run. Nothing here was built or tested locally. The first GitHub run is the first test.

## What the workflows do

- `.github/workflows/ci.yml`: backend (`alembic upgrade head` on an empty database, then `pytest`) and frontend (`npm run typecheck`, `npm test`, `npm run build`). Offline, no secrets. Runs on pull requests and on pushes to branches other than `main` and `master`.
- `.github/workflows/docker.yml`: on a push to `main` or `master`, or a `v*` tag, runs CI, then builds two images and pushes them to GHCR. On pull requests that touch image files it only builds.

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
- The database is SQLite in the `oryva-data` volume at `/data/oryva.db`. Run one backend replica only. Rate limits and AI usage stats are in memory and per process (see "Known technical debt" in [implementation-plan.md](implementation-plan.md)).
- Behind the proxy every user can share one client address, which weakens the register rate limit. This is the existing known issue; deployment does not fix it.
- Back up the volume before upgrading when data matters.
- Put TLS in front of the frontend port (a reverse proxy or your platform's load balancer). The images do not terminate TLS.

## Build locally (optional)

Not needed; GitHub builds the images. The Dockerfiles use the repository root as build context: `docker build -f backend/Dockerfile .` and `docker build -f frontend/Dockerfile .`.
