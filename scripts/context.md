# scripts
Purpose: Helper scripts.
Contents: `check_env.py`: prints `SARVAM_API_KEY: configured` or `SARVAM_API_KEY: missing`, never the value.
Planned, not implemented: `verify_sarvam.py` (Phase 0; only the user runs it).
Depends on: `backend/app/config.py`.
Used by: the user.
Rules: No network calls, except `verify_sarvam.py` when the user runs it.
Status: In progress (Phase 0).
Last updated: 2026-12-25, Phase 1.
