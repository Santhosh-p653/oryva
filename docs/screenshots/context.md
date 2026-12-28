# docs/screenshots
Purpose: Per-module desktop screenshots (1440×900) for repository documentation, captured by `.github/workflows/screenshots.yml`.
Contents:
- `README.md`: embedded gallery of all 10 Oryva module screenshots.
- `01-home.png`: public home landing page.
- `02-login.png`: sign-in page.
- `03-register.png`: account creation page.
- `04-onboarding.png`: Tamil-first reading comfort setup.
- `05-dashboard.png`: dashboard and baseline progress.
- `06-language-change.png`: passage picker language switching.
- `07-reading-page.png`: Tamil paragraph reading page.
- `08-settings.png`: reading comfort and support language settings.
- `09-ai-tools-scan.png`: `/tools/scan` (Document AI, Transliterate, Samvaad Voice Agent, Content Studio Dubbing).
- `10-library.png`: public passage library.
Depends on: `frontend/e2e/screenshots.spec.ts`, `frontend/playwright.screenshots.config.ts`.
Used by: `README.md`, `docs/high-level-design.md`, reviewers, contributors.
Rules: Fake demo account only; zero secrets or real user data. Never commit `docs/screenshots/.tmp/`.
Status: Populated from `v5` GitHub Actions run `52226444909` (2026-12-28).
Last updated: 2026-12-28.
