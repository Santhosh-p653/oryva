# eval
Purpose: Offline checks of question quality, for the Phase 4 generator.
Contents:
- `run_eval.py`: checks the reviewed curated questions (gold set) and, with `--candidates FILE`, scores generated questions against the language rules. No network calls, never reads the API key.
- `dataset/`: evaluation data and thresholds.
Depends on: `backend/app/content.py`, `backend/app/languages/`, `content/curated/`.
Used by: developers; `backend/tests/test_eval.py`.
Rules: No network calls. The tool checks structure and script only. It cannot judge grammar or meaning; that needs a native-speaker review.
Status: Skeleton built (Phase 0 leftover). Run: `python eval/run_eval.py` from the repo root.
Last updated: 2026-12-26.
