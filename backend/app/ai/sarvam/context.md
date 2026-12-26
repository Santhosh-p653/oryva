# backend/app/ai/sarvam
Purpose: Chat client for Sarvam on the official `sarvamai` SDK. Decisions are in [ADR-001](../../../../docs/adr/ADR-001-sarvam-integration.md).
Contents:
- `__init__.py`: public names. Import from the package, not from the modules.
- `client.py`: `SarvamChatClient.complete()`, `RetryPolicy`, `ChatResult`. Timeout, retry with backoff, response validation, usage records.
- `errors.py`: `SarvamError` and its subclasses. Messages hold only status, code and request id.
- `limiter.py`: `CallRateLimiter`, a client-side limiter that waits.
- `question_generation.py`: `QuestionGenerator` (multilingual questions, options and explanations in the passage's language, from `passages.language`), `GenerationStats` (per-language counts), prompt and parser. See [ADR-006](../../../../docs/adr/ADR-006-multilingual-generation.md).
- `usage.py`: `UsageRecord`, `UsageLog`, `Pricing`, `compute_cost`.
Planned, not implemented: speech-to-text and text-to-speech clients (after this layer is verified).
Depends on: `sarvamai`, `httpx`, `backend/app/config.py`.
Used by: `scripts/verify_sarvam.py`, `scripts/verify_sarvam_languages.py`, `backend/tests`.
Rules: Never log prompts, responses or the key. Never show provider errors to users; use `public_message`.
Status: Tested against mocks. One real request pair (English and Tamil) succeeded through `scripts/verify_sarvam.py`.
Last updated: 2026-12-25, Phase 0.
