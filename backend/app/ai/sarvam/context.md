# backend/app/ai/sarvam
Purpose: The only code that calls Sarvam, on the official `sarvamai` SDK. Decisions: [ADR-001](../../../../docs/adr/ADR-001-sarvam-integration.md), [ADR-006](../../../../docs/adr/ADR-006-multilingual-generation.md), [ADR-007](../../../../docs/adr/ADR-007-active-learning-evaluation.md), [ADR-008](../../../../docs/adr/ADR-008-sarvam-products.md).
Contents:
- `__init__.py`: public names. Import from the package, not from the modules.
- `client.py`: `SarvamChatClient.complete()` (`POST /v2/chat/completions`, default `sarvam-105b`), `RetryPolicy`, `call_with_retry`, `ChatResult`. Timeout, retry with backoff, response validation, usage records.
- `decisions_client.py`: Sarvam Prism (`sarvam-prism`), calibrated yes/no answers through `POST /v2/systemone`.
- `dictate_client.py`: Dictate, a short audio clip to text (`POST /v2/dictate`), for voice answers.
- `doc_ai_client.py`: Document AI parse (`POST /doc-ai/v1/job/parse`, poll status, ordered block text), stateless document extraction.
- `dubbing_client.py`: Sarvam Content Studio / Dubbing client (`client.dubbing`: create, upload, start, poll `get_live_status`, `get_export_status`), 12 target languages (Odia `or-IN`), video/audio/SRT exports.
- `errors.py`: `SarvamError` and its subclasses. Messages hold only status, code and request id.
- `evaluation.py`: grounded feedback on active-learning answers and key-idea drafting, on `sarvam-105b` (ADR-007).
- `generation_pipeline.py`: checked quiz-question drafting with `sarvam-105b` and open-weight models; evidence must be in the passage, then a Prism check (P(yes) >= 0.9).
- `limiter.py`: `CallRateLimiter`, a client-side limiter that waits.
- `model_listing.py`: `GET /v2/models`, the Token Factory model list. Used only by the owner-run verify script.
- `model_registry.py`: which Token Factory model does which generation task, with reasoning and token settings.
- `question_generation.py`: `QuestionGenerator` (questions in the passage's language), `GenerationStats` (per-language counts), prompt and parser (ADR-006).
- `samvaad_client.py`: Sarvam Voice Agent (Samvaad) signed-URL proxy client (`GET https://apps.sarvam.ai/api/app-runtime/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url` with `X-API-Key`).
- `screening.py`: Prism screen of a reader's answer before the `sarvam-105b` evaluation call.
- `stt_client.py`: Saaras v4 batch speech-to-text (`saaras:v4`, verbatim), for oral reading of a whole passage.
- `translate_client.py`: Mayura translation (`mayura:v1`) through `POST /translate`.
- `transliterate_client.py`: script transliteration (`POST /transliterate`, up to 1,000 chars) through `client.text.transliterate`.
- `tts_client.py`: Bulbul text-to-speech (`bulbul:v4-flash`) through `POST /text-to-speech`.
- `usage.py`: `UsageRecord`, `UsageLog`, token and product prices, `compute_cost`, usage events.
Depends on: `sarvamai`, `httpx`, `backend/app/config.py`.
Used by: `backend/app/active_learning/`, `backend/app/ai_features.py`, `scripts/verify_sarvam*.py`, `scripts/demo_server.py`, `backend/tests`.
Rules: Never log prompts, responses or the key. Never show provider errors to users; use `public_message`.
Status: All clients tested against mocks. Chat (`sarvam-105b`) confirmed against the real API. Evaluation and key ideas now run with reasoning off (`EVALUATION_REASONING = "none"`), because one live call with `"low"` spent 3999 of 4000 completion tokens on reasoning (ADR-007 amendment, 2026-12-27; not yet confirmed live). Bulbul, Saaras batch, Prism, Mayura, Document AI parse and Transliterate: not yet confirmed against the real API in this repository's records.
Last updated: 2026-12-27.
