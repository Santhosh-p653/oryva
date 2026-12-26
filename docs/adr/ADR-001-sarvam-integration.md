# ADR-001: Sarvam integration

Status: Accepted (v1.0). Date: 2026-12-25. Prices and rate limit confirmed by the owner against Sarvam's published list (2026-12-25).

## Decision

- Use the official `sarvamai` SDK (pinned at 0.1.52), approved by the user. Only `backend/app/ai/sarvam/` calls Sarvam. Only `backend/app/config.py` reads `SARVAM_API_KEY`.
- First client: chat only, `client.chat.completions_v2` on `POST /v2/chat/completions`, default model `sarvam-105b`. The model ID comes from the Sarvam docs. Speech-to-text and text-to-speech come after this layer is verified.
- Each call sets `max_tokens` explicitly. Reasoning tokens count against it, so a low value can end with `finish_reason: length`. The client treats that as an error.
- Timeout: 30 seconds per request.
- Retry: up to 3 attempts with exponential backoff (1 s, 2 s, then 4 s up to 8 s) plus jitter, for 429, 408, 5xx, timeouts and connection errors. A `Retry-After` value is honoured up to 30 seconds. A longer wait is not retried. The SDK's own retries are off.
- No retry for 401 and 403 (bad key), 402 (no credits) and other 4xx.
- Client-side limiter: 50 calls per 60 seconds, waiting rather than failing. Sarvam's limit for `sarvam-105b` on Pay as you go is 60 requests per minute per account (Pro 200, Growth 1,000, Business 2,000), per [Rate limits](https://docs.sarvam.ai/api/getting-started/rate-limits). Raise `DEFAULT_MAX_CALLS` after a plan upgrade. Dictate clips have their own limit (150 per minute on Pay as you go).
- Response validation: at least one choice, non-empty text, `finish_reason` equal to `stop`.
- Usage record per successful call: tokens (prompt, completion, reasoning, cached), latency, attempts and cost. Records live in memory and hold no prompts or responses. Storing them in the database (`AIUsage` table) is part of Phase 4.
- Cost uses the `Pricing` passed to the client. `SARVAM_105B_PRICING` holds the list price for `sarvam-105b`: ₹10 per 1M input tokens and ₹25 per 1M output tokens, the same on every plan, introductory through the end of 2026 ([Pricing](https://docs.sarvam.ai/api/getting-started/pricing)). Reasoning tokens are billed as output. Cached input (₹0.25 per 1M) is not modelled, so estimates are slightly high. `verify_sarvam.py` uses it. Recheck the prices before 2027.
- Dictate (Phase 5) is billed per audio minute: ₹0.50 on Pay as you go.
- Logs carry model, attempt, status, error code, request id and token counts. Never prompts, responses or the key.
- Errors carry only status, code and request id. Users see `public_message`, never the provider text.
- `scripts/verify_sarvam.py` calls Sarvam only when the user runs it. (`scripts/verify_sarvam_languages.py` was added later under the same rule; see [ADR-006](ADR-006-multilingual-generation.md).) Budget: 2 requests, 1000 output tokens each, 3000 tokens in total.
- `sarvam-105b` reasons before it answers, even at `reasoning_effort="low"`. A first real run with a 300-token cap used 299 tokens on reasoning and returned no text. Callers must set `max_tokens` well above the expected answer length. Reasoning can be turned off with `reasoning_effort="none"` on `sarvam-105b` ([models](https://docs.sarvam.ai/api/token-factory/models#reasoning)); `None` does not turn it off. Reasoning stays on with `response_format`, so Phase 4 chooses per call between `"none"` and a large `max_tokens`. The docs cap `max_tokens` at 4096 on Starter, 16384 on Pro and 128000 on Business.

## Consequences

- The app starts without a key. Only the first AI call raises `AINotConfiguredError`.
- Tests use `respx` to mock the SDK's HTTP calls, so they check the real URL, header and body without any network access.
- A timed-out request may still be billed by Sarvam, and a retry sends it again.
- Checked against the real API once (2026-12-25): the English and Tamil requests succeeded with `sarvam-105b`. Retry on 429 and 5xx has only been tested against mocks.
- A one-line greeting used 488 to 588 tokens, mostly reasoning. Budget for this when sizing Phase 4 calls.
