# scripts
Purpose: Helper scripts.
Contents:
- `check_env.py`: prints `SARVAM_API_KEY: configured` or `SARVAM_API_KEY: missing`, never the value.
- `verify_sarvam.py`: the user runs it to check the Sarvam layer with the real key. Makes at most 2 requests, asks first, never prints the key. Tested against mocks, and run once by the owner with a real key (both checks passed).
Depends on: `backend/app/config.py`, `backend/app/ai/sarvam/`.
Used by: the user.
Rules: No network calls, except `verify_sarvam.py` when the user runs it. Agents never run it.
Status: In progress (Phase 0).
Last updated: 2026-12-25, Phase 0.
