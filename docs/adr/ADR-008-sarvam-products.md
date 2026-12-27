# ADR-008: Sarvam products beyond chat (listen, translate, oral reading, checked question drafts)

Status: Proposed. Date: 2026-12-27. Written by the coding agent as a record of the code already in the repository (commit `c4cc8b0`). Every decision below is stated in that code. TODO (owner): confirm each decision, and add the reasons where this record says "reason not recorded".

## Context

Phases 0 to 5 use only chat (`sarvam-105b`) and Dictate. This work adds four more Sarvam products: Bulbul (text-to-speech), Mayura (translation), Saaras v4 batch (speech-to-text for reading a whole passage aloud), and Token Factory's Prism and open-weight models for drafting quiz questions. Adding features must not change silent-reading WPM, Effective WPM, quiz accuracy or baselines (ADR-002, ADR-005).

## Decisions

**Products and models.** Each client is in `backend/app/ai/sarvam/` and uses the shared `call_with_retry`, error mapping and usage events.

| Feature | Product and model | Endpoint | Client |
|---|---|---|---|
| Listen to a passage or to feedback | Bulbul, `bulbul:v4-flash`, one explicit persona speaker per language | `POST /text-to-speech` | `tts_client.py` |
| Translate one sentence or one feedback block | Mayura, `mayura:v1`, `mode="formal"`, source is the passage language, never `auto` | `POST /translate` | `translate_client.py` |
| Oral reading of a whole passage | Saaras v4 batch, `saaras:v4`, `mode="verbatim"` | batch job: create, upload, start, poll, download | `stt_client.py` |
| Yes/no checks | Sarvam Prism, `sarvam-prism`, `noul` questions only, no generation fields | `POST /v2/systemone` | `decisions_client.py`, `screening.py` |
| Question drafting | `sarvam-105b` (primary), `glm5.3-flash` (secondary), `deepseekv4.1-flash-1214` (option) | `POST /v2/chat/completions` | `generation_pipeline.py`, `model_registry.py` |

Sources and the dates they were checked are in each client's docstring. Model IDs come from Sarvam's docs. They have not yet been confirmed against the live API (see Consequences).

**Language codes.** `backend/app/languages/codes.py` holds one table per API family. TTS, translation and batch STT share the 11 BCP-47 codes. Odia is `od-IN` on every API except Dictate (`or-IN`). Chat and Prism take no language code, so the language goes in the prompt. Support comes from the docs, not a live check.

**Checked question drafts.**
- The pipeline runs four checks in order: Pydantic schema; the language registry's structure and script checks (ADR-006); the evidence quote must occur in the passage after NFC and whitespace normalisation (at least 8 characters); Prism, which must judge the question answerable from the passage alone with P(yes) >= 0.9. If Prism is unavailable, the evidence check decides alone and the result records `prism_checked=False`.
- `model_registry.py` sets reasoning and token budgets for each model. `sarvam-105b` uses `reasoning_effort="none"` with 4000 tokens. `glm5.3-flash` uses `"low"` with 8000 tokens, because it always reasons. `deepseekv4.1-flash-1214` uses `"none"` with 4000 tokens. Prompt version: `quiz-v2-evidence`.
- An open-weight model serves a language only after `eval/run_eval.py --model <id>` passes for it on a run file from `scripts/verify_sarvam.py --open-weight`, and the owner adds the language to `enabled_languages`. Today every `enabled_languages` set is empty, so only `sarvam-105b` drafts questions. The code gives the reason: Sarvam publishes no language list for these models.
- Drafted questions are stored `UNREVIEWED` with `questions.model` and `questions.prompt_version` (migration `0006`). They are never part of the quiz, accuracy, Effective WPM or baselines.

**Answer screening.** Before the `sarvam-105b` evaluation call (ADR-007), Prism screens the reader's answer (`screening.py`). TODO: record what the screen rejects and why. The reason is not recorded in the code header.

**Keeping metrics clean.**
- Listening sessions (`listening_sessions`) and oral readings (`oral_readings`) are their own tables. They never feed silent-reading WPM, Effective WPM or baselines.
- Any translation marks the reading session `assisted` (migration `0007`), which keeps it out of baselines.
- Oral WPM = matched words / audio minutes. `backend/app/oral_reading.py` aligns the transcript to the passage with a word-level Levenshtein alignment and the ADR-002 word rule, labelling each word matched, substituted, skipped or inserted. Recognition errors count as substitutions, so oral WPM is a lower bound.

**Cost and limits.**
- Prices are in `usage.py` (₹, excluding GST, checked 2026-12-27). Bulbul v4 Flash costs ₹2 per 1000 characters, Mayura ₹2 per 1000 characters, Saaras v4 batch ₹0.49 per audio minute (billed per second) and Prism ₹4 per 1M input tokens. Open-weight token prices are in `TOKEN_PRICING`. The introductory prices run through the end of 2026, so recheck them in January 2027.
- Each API family has its own process-wide limiter, kept under Sarvam's Pay-as-you-go limits (`limiter.py`): chat 50, open-weight 45, Prism 100, TTS 120, translate 50, batch STT 15 (polls included) and Dictate 120 calls per minute.
- Every call writes one `ai_usage` row (product, model, units, cost, latency, status; never text, audio or the key), attributed to the request's user (`ai_usage.py`).
- Each user has a daily budget, `ORYVA_AI_DAILY_BUDGET_INR`, default ₹5 (`config.py`). A call that would exceed it is refused before it is sent. `GET /api/ai/usage` returns today's spend by product.

**Storage.**
- Audio is not stored, except the text-to-speech cache, which holds only audio generated from passage or feedback text.
- Oral-reading uploads go to a temporary file and are deleted after upload to Sarvam. The upload cap is 20 MB, and recordings must be 5 s to 15 min long.
- Translations are cached in `translation_cache` (migration `0007`).

**Owner-run checks (`AGENTS.md` rule 6).** `scripts/verify_sarvam.py` has `--open-weight`, `--prism`, `--tts`, `--stt` and `--translate` flags. Each has its own call cap and rupee cap and asks before sending. Agents never run them. In `--open-weight` run files, `usage.tokens` and `usage.cost_inr` are the generating model's own usage, and the Prism checks are recorded separately as `prism_tokens` and `prism_cost_inr` (fixed 2026-12-27), so `run_eval.py --model` compares models on their own cost.

## Consequences

- **Not yet confirmed live.** Bulbul, Mayura, Saaras batch, Prism and the open-weight models are tested only against mocks. The owner needs to run the verify flags once. Until then the model IDs, the persona speaker names (the Malayalam and Odia personas are newer than SDK 0.1.52) and the response shapes are taken from the docs.
- In Indian languages, Prism's 0.9 threshold drops more drafted questions than in English (about 38% of answers reach 0.9, against 68% in English, per the Prism docs cited in `decisions_client.py`). The code treats this as expected.
- Open-weight models stay off for every language until an eval run passes, so question drafting costs only `sarvam-105b` (plus the Prism checks) for now.
- The ₹5 daily budget per user also limits how much a single user can use Oryva's AI features in a day.

## Addendum (2026-12-27): Stateless Document AI Parse and Transliterate

Added on branch `feat/transliterate` as a minimal utility module (`/tools/scan`) using `sarvamai` 0.1.52 with no new dependencies and no database migrations:

| Feature | Endpoint | Client | Route | Limit / Price (Pay-as-you-go) |
|---|---|---|---|---|
| Document AI parse (PDF/PNG/JPEG/TIFF, max 5 MB) | `POST /doc-ai/v1/job/parse` (sync internal poll ≥5 s, 90 s timeout) | `doc_ai_client.py` | `POST /api/tools/doc-parse` | 15 RPM limiter (conservative) / ₹0.50 per page |
| Transliterate (≤1,000 chars) | `POST /transliterate` | `transliterate_client.py` | `POST /api/tools/transliterate` | 45 RPM limiter (limit 50) / ₹2.00 per 1,000 chars |

- Both use Oryva's 11 BCP-47 language codes (`od-IN` for Odia) in `backend/app/languages/codes.py`, `require_budget()`, and `ai_usage` logging (never text, filenames, or document bytes).
- Uploaded files are written to a temp file and deleted in a `finally` block. Parsed text and transliterations are not persisted and never touch silent-reading WPM, Effective WPM, quizzes, or baselines.
- Not yet confirmed against the live Sarvam API.
