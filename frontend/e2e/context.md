# frontend/e2e
Purpose: Playwright scripts that record the demo video. Not part of `npm test`, and not run in CI.
Contents:
- `short.spec.ts`: short flow with no AI calls: register a fake user, onboarding (Tamil, serif, larger text), dashboard, switch the passage picker between Hindi, English and Tamil, open a Tamil passage. This produced the pushed 20-second clip.
- `release.spec.ts`: deterministic 1080p release walkthrough for `.github/workflows/release-video.yml` (home, register fake user, Tamil onboarding, dashboard, HI/EN/TA picker, Tamil paragraph reading, `/tools/scan` Document AI/Transliterate/Samvaad UI, library). Zero live AI calls.
- `demo.spec.ts`: full flow: onboarding, paragraph and RSVP reading, quiz with WPM, comprehension and Effective WPM, one live AI feature (recall feedback), Tamil and Hindi passages, dashboard. Has not passed yet (the AI step failed in the 2026-12-26 runs).
- `warmup.ts`: Playwright global setup; requests each route once so the first page loads are faster. No browser, so it is not in the video.
Depends on: `../playwright.config.ts`, a running frontend on port 3000 and backend on port 8000 (`scripts/demo_server.py`), `content/curated/questions.json` (answers for the quiz).
Used by: the owner, to re-record the demo. Commands: [`docs/demo/context.md`](../../docs/demo/context.md).
Rules: Fake data only. No terminal, DevTools or key on screen. Live Sarvam calls only under the demo exception in `AGENTS.md` rule 6.
Status: `short.spec.ts` passed on 2026-12-26.
Last updated: 2026-12-27.
