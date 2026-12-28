# deploy
Purpose: Files for running the published images.
Contents:
- `docker-compose.yml`: backend and frontend from GHCR, with a volume for the SQLite file.
- `Caddyfile`: optional automatic HTTPS reverse proxy (`caddy:2-alpine`) for DuckDNS or any custom domain (`{$ORYVA_DOMAIN}` → `frontend:3000`, `Permissions-Policy: microphone=(self)`).
- `.env.example`: variables the compose file reads. Copy to `deploy/.env` and edit it yourself.
- `context.md`: this file.
Depends on: images built by `.github/workflows/docker.yml`.
Used by: whoever deploys. Steps are in `docs/deployment.md`.
Rules: `deploy/.env` is git-ignored. Never commit a key.
Status: Written, not yet run.
Last updated: 2026-12-27.
