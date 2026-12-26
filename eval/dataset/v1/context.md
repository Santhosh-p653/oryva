# eval/dataset/v1
Purpose: Evaluation set v1: where the gold data lives and the pass thresholds.
Contents:
- `manifest.json`: points to the gold passages and questions in `content/curated/` (only `reviewed` questions count) and sets two thresholds. Nothing from `content/curated/` is copied here.
Depends on: `content/curated/passages.json`, `content/curated/questions.json`.
Used by: `eval/run_eval.py`.
Rules: The gold data has one home, `content/curated/`. TODO: the owner has not confirmed the thresholds (gold 100%, candidates 90%).
Status: Built.
Last updated: 2026-12-26.
