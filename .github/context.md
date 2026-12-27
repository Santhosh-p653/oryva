# .github
Purpose: GitHub configuration.
Contents:
- `workflows/`: GitHub Actions (CI tests, image build and publish).
Depends on: nothing.
Used by: GitHub.
Rules: Workflows make no Sarvam calls and use no secrets other than the built-in `GITHUB_TOKEN`. See `docs/deployment.md`.
Status: Written, not yet run on GitHub.
Last updated: 2026-12-27.
