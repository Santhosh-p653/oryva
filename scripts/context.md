# scripts
Purpose: Helper scripts.
Contents:
- `check_env.py`: prints `SARVAM_API_KEY: configured` or `SARVAM_API_KEY: missing`, never the value.
- `verify_sarvam.py`: the user runs it to check the Sarvam layer with the real key. Makes at most 2 requests, asks first, never prints the key. Tested against mocks, and run once by the owner with a real key (both checks passed).
- `verify_sarvam_languages.py`: the user runs it to probe `sarvam-105b` chat support per language (one request each, asks first, changes no files, prints which registry entries to mark verified). Tested against mocks, and run once by the owner with a real key on 2026-12-26: all 11 languages passed (568 tokens).
Depends on: `backend/app/config.py`, `backend/app/ai/sarvam/`, `backend/app/languages/`.
Used by: the user.
Rules: No network calls, except `verify_sarvam.py` and `verify_sarvam_languages.py` when the user runs them. Agents never run it.
Status: In progress (Phase 0).
Last updated: 2026-12-25, Phase 0.
