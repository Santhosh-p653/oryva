# ADR-007: Active learning, Dictate voice input and grounded evaluation

Status: Proposed. Date: 2026-12-26. Spec: `.kiro/specs/phase-5-active-learning/`. Owner approved decisions D1 to D6 on 2026-12-26.

## Context

Phase 5 adds three activities after a finished reading: reverse outline, analogy and recall in the reader's own words. Answers can be typed or spoken. `sarvam-105b` evaluates them against the passage. Phase 5 is additive: reading, WPM, Effective WPM, quiz scoring, baselines and the language registry do not change.

## Decisions

**Activities**
- Reverse outline: the reader writes a central idea, supporting points and evidence. The passage's key ideas are not shown until feedback (R1).
- Analogy: the model drafts 2 to 4 concepts per passage, and the reader picks one or types their own (D2, as the owner asked).
- Recall: open answers to the reviewed curated questions, shown without options. The correct option is the reference. Recall never changes quiz accuracy, Effective WPM or baselines (D3).
- Answers are stored once and never edited. A revision is a new attempt with `revision_of` set.

**Key ideas (D1)**
- On first use the model drafts the passage's central idea, supporting points, evidence and concepts. Each must quote the passage; items that do not are dropped. They are stored once in `passage_key_ideas` as `UNREVIEWED` and reused for every attempt. The UI says they are AI-drafted and unreviewed.

**Evaluation**
- Model `sarvam-105b`, `POST /v2/chat/completions` through the shared `SarvamChatClient`. `max_tokens=4000` (under the Starter cap of 4096), temperature 0.3 (D6). Reasoning: originally `"low"` (D6); changed to `"none"` on 2026-12-27, see the amendment below.
- Reply is strict JSON validated by Pydantic (`extra="forbid"`): overall level (`strong`, `adequate`, `partial`, `weak`) with a summary, coverage per reference, strengths, missing concepts, misconceptions, unsupported claims, 1 to 5 suggestions, missing connections (outline), relation mapping and break points (analogy). **No numeric score.**
- Grounding: every strength quote and misconception quote must occur in the passage, and every reader claim and analogy mapping must occur in the reader's text (NFC, case, quote marks and whitespace normalised; at least 8 characters). Anything that fails is dropped and counted in `checks.dropped_ungrounded`.
- Guardrails cap the model's level: misconceptions or unsupported claims cap it at `adequate`, most references missing caps it at `partial`, and most analogy relations failing caps it at `weak`. The model's own level and each cap are stored.
- Feedback must be in the passage's language (script check from the ADR-006 registry). Languages not available in the registry return the existing `LanguageError`.
- Passage and reader text are sent as tagged data. The tags are stripped from inputs first, and the prompt tells the model to ignore instructions inside them.
- A failed evaluation keeps the saved answer with `evaluation_status=failed` and an error code. `POST /api/activities/{id}/evaluate` retries it. Success and failure counts are tracked per activity and language (`GenerationStats`, in memory).

**Voice input through Dictate (D4, D5)**
- `POST /v2/dictate` (clip, 30 s or less) through `SarvamDictateClient`, which shares the retry, limiter and error mapping with the chat client (`call_with_retry` in `client.py`).
- `language_code` always comes from the passage, never `auto`. `style.preset="none"`, so Dictate does not clean away the reader's slips. Both `text` and the raw `transcript` are returned.
- Languages: the 23 Dictate languages from Sarvam's docs, in `backend/app/languages/dictate.py`, separate from the chat registry. Odia is `or-IN` here and `od-IN` in the chat registry. Support is from documentation, not a live check.
- The browser sends the clip as the raw request body (`Content-Type: audio/*`, 5 MB cap). No `python-multipart` dependency was added. Audio is never stored. The transcript is stored only when the reader submits.
- The text goes into the text box for the reader to check and edit. Typing always works; voice is optional.
- Cost: ₹0.50 per audio minute on Pay as you go. Degraded clips are not billed.

**Security**
- Routes need a signed-in user and an allowed `Origin`, and they are scoped to the user's own reading sessions.
- Rate limits per user: evaluation 10 per minute, transcription 20 per minute.
- Errors are `{"detail", "error": {"code", "message", "details"}}` and never carry provider text.
- Logs never hold prompts, passages, reader text, transcripts, audio or the key.

## Consequences

- Rubric quality depends on the AI-drafted key ideas until a person reviews them.
- The quote check blocks invented evidence. It cannot catch a wrong judgement about a real quote, so feedback is labelled as AI feedback.
- All 11 registry languages now have curated passages (3 each), so Phase 5 can run on any of them.
- Dictate support for each language is from the docs. A live Dictate check (`scripts/verify_sarvam_dictate.py`) is planned and needs the AGENTS.md rule 6 exception.

## Amendment (2026-12-27): reasoning off for evaluation and key ideas

- **Evidence.** In the 2026-12-26 demo recording, one live key-idea call with `reasoning_effort="low"` returned 489 prompt and 4000 completion tokens, 3999 of them reasoning. The reply hit `max_tokens` with no usable JSON, and the activities page showed "Activities are not available".
- **Docs.** On `sarvam-105b`, reasoning tokens count against `max_tokens`, and `reasoning_effort: "none"` turns thinking off on `/v2` ([models: Reasoning](https://docs.sarvam.ai/api/token-factory/models#reasoning), [sarvam-105b known limitations](https://docs.sarvam.ai/api/token-factory/models/sarvam-105b#known-limitations)).
- **Change.** `EVALUATION_REASONING = "none"` in `backend/app/ai/sarvam/evaluation.py`, for both `draft_key_ideas` and `Evaluator.evaluate`. `max_tokens` stays 4000 because the Starter cap is 4096. This matches question generation (ADR-006, `model_registry.py`).
- **Trade-off.** Judgements may be less careful without thinking. The grounding checks and guardrails above still apply, because they do not depend on the model. If the owner moves to a plan with a higher cap, reasoning can go back to `"low"` with a larger `max_tokens`.
- **Status.** Changes D6 (owner-approved `"low"`). Made by the coding agent; needs the owner's confirmation. Not yet confirmed with a live call.
