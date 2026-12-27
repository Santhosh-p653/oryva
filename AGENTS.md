# AGENTS.md

> These rules come from the spec and the user's brief. Replace or extend with the brief's full list when available.

1. Do only what the current task states. No extra features or refactors.
2. Never request, print, store or commit `SARVAM_API_KEY` or any secret.
3. Never read, print or overwrite an existing `.env`.
4. Only `backend/app/config.py` reads the key. Only `backend/app/ai/sarvam/` calls Sarvam.
5. Approved dependencies. Anything else needs a stated reason and user approval.
   - Backend: `python-dotenv`, `pytest`, `pytest-asyncio`, `respx`, `fastapi`, `uvicorn`, `pydantic` (v2, with `email` extra), `sqlalchemy`, `alembic`, `httpx`, `argon2-cffi`, `regex` (grapheme counting, ADR-002; approved 2026-12-26).
   - Frontend: `next`, `react`, `react-dom`, `typescript`, `vitest`, `jsdom`, `@testing-library/react`, `axe-core`, and their `@types/*` packages. Also `lucide-react` (icons; approved 2026-12-27), `@sarvam/voice-agents-sdk` (official browser Voice Agents SDK; approved 2026-12-27), and `@playwright/test` (dev only, for the demo recording with the installed Edge; approved 2026-12-26).
6. Make no network calls in tests or scripts. **Exception:** these owner-run verify scripts may call Sarvam, but only when the user runs them: `scripts/verify_sarvam.py` (including `--open-weight`, `--prism`, `--tts`, `--stt` and `--translate`), `scripts/verify_sarvam_languages.py` and `scripts/verify_sarvam_dictate.py`. Each asks before sending, has its own call cap and rupee cap, and never prints the key. Agents write them and test them against mocks, and never run them. (Approved by the owner, 2026-12-27. A separate, earlier exception covered live calls in the 2026-12-26 demo recording only, capped at 10 calls and stopping on a 402 or 429.)
7. Use fake keys in tests, such as `test-key-do-not-use`.
8. Every folder has exactly one `context.md`, listing every file in the folder. Update it when contents change.
9. Folders without code say "Planned, not implemented. Phase N." Create no empty code files or stubs.
10. Do not invent content. Mark missing input as TODO and ask.
11. Each fact lives in one document. Link to it from others.
12. Stage files by name. Never `git add .` or `git add -A`. Confirm `.env` is not staged.
13. Do not push without explicit user confirmation.
14. Report what you verified and what you could not verify. Never claim a test passed unless you ran it.
15. Word counting for English and Tamil follows ADR-002 once it exists.
16. Phase 1 makes no AI calls. Keep the UI voice-ready: every control has a visible label, passages carry a `lang` attribute, focus moves to new step headings, and status changes use live regions.

## Sarvam AI

Before writing or changing code that calls Sarvam AI, read https://docs.sarvam.ai/api/developer-tools/build-with-ai.md and follow its "Instructions for AI agents". Look up every endpoint, parameter and model ID in the docs instead of relying on memory. Use the official `sarvamai` SDK and read the key from `SARVAM_API_KEY` through `config.py`.
