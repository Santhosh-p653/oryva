# frontend
Purpose: Next.js (App Router) web app.
Contents: `package.json`, `tsconfig.json`, `next.config.mjs` (forwards `/api` to the backend), `vitest.config.ts`, `src/`.
Layout: `src/app/` routes, `src/components/` UI, `src/lib/` API client, settings, validation, contrast helpers.
Run: `npm install`, then `npm run dev` (port 3000).
Test: `npm test` (vitest, jsdom, Testing Library, axe-core). Status: not yet run.
Depends on: backend API at `ORYVA_BACKEND_URL` (default `http://localhost:8000`).
Used by: end users.
Rules: No tokens or secrets in local storage. Design tokens come from `docs/design-guide.md`. Keep the UI voice-ready (`AGENTS.md` rule 16).
Status: In progress (Phase 1).
Last updated: 2026-12-25, Phase 1.
