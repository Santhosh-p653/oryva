# frontend/e2e
Purpose: Playwright scripts for release video recording, module screenshots, and the earlier demo clip. Not part of `npm test`.
Contents:
- `short.spec.ts`: short flow with no AI calls: register a fake user, onboarding (Tamil, serif, larger text), dashboard, switch the passage picker between Hindi, English and Tamil, open a Tamil passage.
- `release.spec.ts`: deterministic ~80-second 1080p release walkthrough for `.github/workflows/release-video.yml` (home, login, register fake user, Tamil onboarding, dashboard, HI/EN/TA picker, Tamil paragraph reading, settings, `/tools/scan` Document AI/Transliterate/Samvaad/Content Studio, library). Zero live AI calls.
- `screenshots.spec.ts`: captures 10 per-module desktop screenshots (1440×900) into `docs/screenshots/` for `.github/workflows/screenshots.yml`.
- `demo.spec.ts`: full flow with live AI recall feedback (has not passed yet; 2026-12-26 runs).
- `warmup.ts`: Playwright global setup; requests each route once so the first page loads are faster. No browser, so it is not in the video.
Depends on: `../playwright.config.ts`, `../playwright.release.config.ts`, `../playwright.screenshots.config.ts`, a running frontend on port 3000 and backend on port 8000 (`scripts/demo_server.py`).
Used by: GitHub Actions (`release-video.yml`, `screenshots.yml`) and the owner. Commands: [`docs/demo/context.md`](../../docs/demo/context.md), [`docs/release-video.md`](../../docs/release-video.md).
Rules: Fake data only. No terminal, DevTools or key on screen. Live Sarvam calls only under the demo exception in `AGENTS.md` rule 6.
Status: `release.spec.ts` extended to ~80 s; `screenshots.spec.ts` added (2026-12-28).
Last updated: 2026-12-28.
