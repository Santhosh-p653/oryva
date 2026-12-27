# backend/app/active_learning
Purpose: Phase 5 routes and logic for reverse outline, analogy and recall, with Dictate voice input and grounded evaluation. Rules: [ADR-007](../../../docs/adr/ADR-007-active-learning-evaluation.md); the Prism screen and budget: [ADR-008](../../../docs/adr/ADR-008-sarvam-products.md).
Contents:
- `__init__.py`: exports `register_active_learning`.
- `router.py`: routes for activity options, transcription (raw audio body), submit, retry and history. Builds the shared chat, Dictate and Prism clients with per-family limiters and the `ai_usage` sink; binds usage to the user and applies the daily budget.
- `schemas.py`: request and response models (`ActivityIn`, `AttemptOut`, `ActivityOptionsOut`, ...).
- `service.py`: key ideas (drafted once, `UNREVIEWED`), attempts, evaluation, the Prism screen before evaluation, and user-safe messages (`PUBLIC_MESSAGES`).
Depends on: `app/ai/sarvam/`, `app/languages/`, `app/ai_usage.py`, `app/models.py`, `app/repository.py`.
Used by: `app/main.py`, `backend/tests/test_active_learning_api.py`, `backend/tests/test_ai_products.py`.
Rules: never change quiz attempts, accuracy, Effective WPM or baselines. Never store audio. Never log reader text.
Status: Built and tested against mocks. Not run against the real API by an agent.
Last updated: 2026-12-27.
