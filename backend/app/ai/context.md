# backend/app/ai
Purpose: AI integrations. Holds the only code allowed to call Sarvam.
Contents:
- `sarvam/`: the Sarvam client layer. See its `context.md`.
Depends on: `backend/app/config.py`.
Used by: future feature modules (Phase 4 onward).
Rules: Only `sarvam/` calls Sarvam.
Status: In progress (Phase 0).
Last updated: 2026-12-25, Phase 0.
