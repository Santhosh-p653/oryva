# frontend
Purpose: Next.js (App Router) web app.
Contents: `Dockerfile` (see `docs/deployment.md`; copies `content/curated/passages.json` for `/library`), `package.json` (`dev` uses Turbopack; `video:generate` invokes `scripts/generate_release_video.mjs`; icons from `lucide-react`), `src/middleware.ts` (sends visitors without a session cookie from app routes to `/login?next=`) and `src/middleware.test.ts`, `package-lock.json`, `tsconfig.json`, `next.config.mjs` (forwards `/api` to the backend; proxy timeout 120 s because AI requests can take over 30 s), `vitest.config.ts`, `playwright.config.ts` (demo recording only, see [`docs/demo/context.md`](../docs/demo/context.md)), `playwright.release.config.ts` (1080p release-video recording, see [`docs/release-video.md`](../docs/release-video.md)), `src/`, `e2e/`. Generated and not committed: `next-env.d.ts`, `tsconfig.tsbuildinfo`.
Layout: `src/app/` routes, `src/components/` UI, `src/lib/` API clients, settings, validation, contrast helpers, `e2e/` Playwright demo scripts.
Run: `npm install`, then `npm run dev` (port 3000).
Test: `npm test` (vitest, jsdom, Testing Library, axe-core). Last run 2026-12-26: 77 passed. `tsc --noEmit`: clean (2026-12-26). The ADR-008 component tests (`aiProducts.test.tsx`) were added after that run and have not been run by me.
Depends on: backend API at `ORYVA_BACKEND_URL` (default `http://localhost:8000`).
Used by: end users.
Rules: No tokens or secrets in local storage. Design tokens come from `docs/design-guide.md`. Keep the UI voice-ready (`AGENTS.md` rule 16). `@playwright/test` is a dev dependency for the demo only (approved by the owner, 2026-12-26); it drives the installed Microsoft Edge, no bundled browser.
Status: Phases 1 to 5 UI built; ADR-008 product UI (listen, translate, oral reading, AI-drafted questions) built.
Last updated: 2026-12-27.
