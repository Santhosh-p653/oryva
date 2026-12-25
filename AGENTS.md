# AGENTS.md

> Draft. The brief's fifteen rules are not in the repo. These rules come from the spec. Replace or extend with the brief's list.

1. Do only what the current task states. No extra features or refactors.
2. Never request, print, store or commit `SARVAM_API_KEY` or any secret.
3. Never read, print or overwrite an existing `.env`.
4. Only `backend/app/config.py` reads the key. Only `backend/app/ai/sarvam/` calls Sarvam.
5. Add no dependency beyond `python-dotenv` and `pytest` without a stated reason and user approval.
6. Make no network calls in tests or scripts.
7. Use fake keys in tests, such as `test-key-do-not-use`.
8. Every folder has exactly one `context.md`, listing every file in the folder. Update it when contents change.
9. Folders without code say "Planned, not implemented. Phase N." Create no empty code files or stubs.
10. Do not invent content. Mark missing input as TODO and ask.
11. Each fact lives in one document. Link to it from others.
12. Stage files by name. Never `git add .` or `git add -A`. Confirm `.env` is not staged.
13. Do not push without explicit user confirmation.
14. Report what you verified and what you could not verify.
15. Word counting for English and Tamil follows ADR-002 once it exists.
