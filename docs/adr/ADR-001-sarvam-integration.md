# ADR-001: Sarvam integration

Status: Proposed (Phase 0). Date: 2026-12-25. Confirm the points marked TODO.

## Decision

- Use the official `sarvamai` SDK (pinned at 0.1.52), approved by the user. Only `backend/app/ai/sarvam/` calls Sarvam. Only `backend/app/config.py` reads `SARVAM_API_KEY`.
- First client: chat only, `client.chat.completions_v2` on `POST /v2/chat/completions`, default model `sarvam-105b`. The model ID comes from the Sarvam docs. Speech-to-text and text-to-speech come after this layer is verified.
- Each call sets `max_tokens` explicitly. Reasoning tokens count against it, so a low value can end with `finish_reason: length`. The client treats that as an error.
- Timeout: 30 seconds per request.
- Retry: up to 3 attempts with exponential backoff (1 s, 2 s, then 4 s up to 8 s) plus jitter, for 429, 408, 5xx, timeouts and connection errors. A `Retry-After` value is honoured up to 30 seconds. A longer wait is not retried. The SDK's own retries are off.
- No retry for 401 and 403 (bad key), 402 (no credits) and other 4xx.
- Client-side limiter: 20 calls per 60 seconds, waiting rather than failing. TODO: replace with the limit of our Sarvam plan.
- Response validation: at least one choice, non-empty text, `finish_reason` equal to `stop`.
- Usage record per successful call: tokens (prompt, completion, reasoning, cached), latency, attempts and cost. Records live in memory and hold no prompts or responses. TODO: store them in the database when Phase 4 needs reporting.
- Cost uses prices passed in by the caller. None are built in. TODO: add the current Sarvam prices from the price list.
- Logs carry model, attempt, status, error code, request id and token counts. Never prompts, responses or the key.
- Errors carry only status, code and request id. Users see `public_message`, never the provider text.
- `scripts/verify_sarvam.py` is the only script that calls Sarvam, and only when the user runs it. Budget: 2 requests, 1000 output tokens each, 3000 tokens in total.
- `sarvam-105b` reasons before it answers, even at `reasoning_effort="low"`. A first real run with a 300-token cap used 299 tokens on reasoning and returned no text. Callers must set `max_tokens` well above the expected answer length. TODO: check whether reasoning can be turned off for this model, because it affects cost and latency for question generation.

## Consequences

- The app starts without a key. Only the first AI call raises `AINotConfiguredError`.
- Tests use `respx` to mock the SDK's HTTP calls, so they check the real URL, header and body without any network access.
- A timed-out request may still be billed by Sarvam, and a retry sends it again.
- Checked against the real API once (2026-12-25): the English and Tamil requests succeeded with `sarvam-105b`. Retry on 429 and 5xx has only been tested against mocks.
- A one-line greeting used 488 to 588 tokens, mostly reasoning. Budget for this when sizing Phase 4 calls.
