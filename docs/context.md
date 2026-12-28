# docs
Purpose: Project documentation.
Contents:
- `problem.md`, `idea.md`: what is broken and the product idea.
- `case-study.md`: three real family feedbacks (grandma, mom, girlfriend), solutions shipped, and post-feedback `v3.0` hardening.
- `architecture.md`: diagrams, module boundaries, metric definitions, security rules.
- `high-level-design.md`, `low-level-design.md`: components and flows; interfaces and algorithms.
- `schema.md`: database tables (implemented and planned).
- `design-guide.md`: brand colors and design tokens.
- `ui-style-guide.md`: components, layout, accessibility.
- `implementation-plan.md`: phases and checklists.
- `deployment.md`: CI, GHCR images, how to run them.
- `release-video.md`: automated ~80s 1080p release-video pipeline, Bulbul EN/TA narration, optional Sarvam Tamil dubbing, GitHub Secrets, and tag-trigger guide.
- `screenshots/`: per-module desktop screenshots (1440×900) captured by `.github/workflows/screenshots.yml`.
- `adr/`: decision records (001 to 008).
- `demo/`: the README demo video and how to re-record it.
Depends on: nothing.
Used by: everyone working on Oryva.
Rules: Each fact lives in one document; others link to it.
Status: v3.0 released (2026-12-27).
Last updated: 2026-12-27.
