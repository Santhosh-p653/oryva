# Design: Phase 5, Active Learning

Status: DRAFT for owner review.

## 1. Findings from inspecting the repository (2026-12-26)

| # | Finding | Evidence |
|---|---|---|
| F1 | **Phase 4 is not built.** The brief refers to "Phase 4 multilingual translation" and "Phase 4 STT/TTS". Neither exists. The plan lists Phase 4 as "Not started", and a search finds no translation, STT, TTS or Dictate code. | `docs/implementation-plan.md`, repo search |
| F2 | What exists from the AI side: `SarvamChatClient`, and `QuestionGenerator` (ADR-006), which is not wired to any route or table. | `backend/app/ai/sarvam/` |
| F3 | The plan assigns Dictate to Phase 5, so Phase 5 builds the Dictate client. `client.dictate` exists in the installed `sarvamai` 0.1.52. | plan; SDK check |
| F4 | Dictate takes a file as multipart. FastAPI's multipart parsing needs `python-multipart`, which is **not installed and not on the approved list** (AGENTS.md rule 5). | `pip list`; AGENTS.md |
| F5 | The language registry stores Odia as `od-IN` (right for chat). Dictate uses `or-IN`. Only `en` and `ta` are in scope here, so no clash yet. | build-with-ai.md; registry |
| F6 | Dictate "writes what the person meant": it drops fillers and fixes slips. That can hide a reader's misconception. | Dictate overview |
| F7 | `SarvamChatClient.complete()` has no `response_format`, and its retry loop is inside `complete()`. | `client.py` |
| F8 | Curated questions are reviewed and have a correct option, which is usable as a reference answer. There are no curated key ideas, outlines or analogy concepts. | `content/curated/` |
| F9 | `main.py` holds all routes in one app. There is no router package. | `backend/app/context.md` |
| F10 | AGENTS.md rule 6 allows only `scripts/verify_sarvam.py` to call Sarvam. ADR-006 added a second script without a rule change. | AGENTS.md |

## 2. Conflicts and proposed resolutions

| Conflict | Resolution proposed |
|---|---|
| F1: brief lists Phase 4 items to preserve that do not exist | Nothing to regress for them. Phase 5 does not depend on Phase 4. The existing "no translation" rule (ADR-006) is kept: Phase 5 never translates a passage. |
| F4: multipart needs an unapproved dependency | Accept the clip as the raw request body (`Content-Type: audio/*`) and read it with `await request.body()`. Our server then builds the multipart call to Sarvam through the SDK. No new dependency. |
| F5: code mismatch | Add `languages/dictate.py` with its own map `{"en": "en-IN", "ta": "ta-IN"}`. Leave `registry.py` untouched, as R7 requires. |
| F6: Dictate may clean away errors | Request `style.preset="none"` and the default `transcribe` mode, keep both `text` and `transcript`, and show the reader the text to edit. Only the reader's final text is evaluated. To confirm against the clip reference before coding. |
| F7: client lacks shared retry | Do not touch `complete()`. Evaluation uses prompt-and-parse JSON with Pydantic, as `QuestionGenerator` does. For Dictate, move the retry loop into a small shared helper in `client.py` that both clients call. The 25 client tests guard that change. If you prefer zero edits to `client.py`, the Dictate client copies the loop instead (about 30 duplicated lines). |
| F8: no ground truth for outlines and analogies | See decision D1. |
| F9: no router package | Add `backend/app/active_learning/router.py` as an `APIRouter` and one `include_router` line in `create_app`. Reuse the existing auth, Origin and rate-limit helpers. |
| F10: rule 6 | A live Dictate check needs a real audio file. See decision D4. |

## 3. Decisions needed from the owner

- **D1, key ideas source (blocks outlining and analogy).** The evaluation must compare the reader's work with the passage's key ideas, and no key ideas exist.
  - A. The model drafts them from the passage on first use, stored as `UNREVIEWED`, reused for every later attempt. No new content from me. The rubric is only as good as the draft until a person reviews it. **Recommended.**
  - B. Hand-written key ideas for the 6 passages (you or reviewers write them; I add TODO placeholders). Most reliable, slowest, and rule 10 stops me writing them.
  - C. The model derives ideas on every evaluation. Cheapest to build, but the rubric changes between attempts.
- **D2, analogy concepts.** Proposed: the key-ideas draft also lists 2 to 4 concepts, and the reader picks one. Alternative: the reader names any concept.
- **D3, "answer comprehension questions by voice".** Proposed: open recall (R3), using the curated questions without options, so MCQ scoring stays untouched. Alternative: speak the option number for the existing MCQ, which needs fuzzy matching and touches quiz submission, so I do not recommend it.
- **D4, live check of Dictate.** Proposed: `scripts/verify_sarvam_dictate.py`, run by you with a WAV file you supply, asks first, one request. It needs rule 6 extended to name it (you decide). Without it, Dictate stays mock-tested only.
- **D5, Dictate language support.** English and Tamil are named in Dictate's own language list, so I propose enabling voice for them on that documentation. This is weaker than ADR-006's live verification for chat. Say if you want voice off until a live check passes.
- **D6, evaluation reasoning.** Proposed `reasoning_effort="low"`, `max_tokens=4000`, so the model reasons a little before judging. Recorded in ADR-007.

## 4. Architecture

```
Browser ── text ─────────────┐
   │                          ▼
   └─ audio clip ─► POST /transcribe ─► ai/sarvam/dictate_client ─► Sarvam /v2/dictate
                       (no storage)            │
                       returns text + transcript, reader edits

Reader submits text ─► POST /activities ─► save attempt (original text, immutable)
                                              │
                                              ▼
                         active_learning/service ──► ai/sarvam/evaluation ──► SarvamChatClient ──► /v2/chat/completions
                                              │             (prompt, parse, Pydantic)
                                              ▼
                         grounding check (quotes in passage / reader text) ─► save evaluation
```

- Voice and evaluation never call each other. The transcribe route returns text only; the activity route receives text only.
- `active_learning/` imports nothing from the reading or quiz internals except the existing `Passage`, `Question` and `ReadingSession` models, read-only.
- Only `ai/sarvam/` talks to Sarvam. New files there: `dictate_client.py`, `evaluation.py`.

## 5. Data model (migration `0004_active_learning`)

`passage_key_ideas`
| Column | Type | Notes |
|---|---|---|
| id | string PK | `{passage_id}-k{n}` |
| passage_id | FK passages | |
| position | int | unique with passage_id |
| kind | string | `central`, `supporting`, `evidence`, `concept` |
| text | text | in the passage's language |
| review_status | string | `UNREVIEWED` or `reviewed` |
| created_at | datetime | |

`activity_attempts`
| Column | Type | Notes |
|---|---|---|
| id | string PK | UUID |
| user_id | FK users, cascade | |
| reading_session_id | FK reading_sessions, cascade | must be finished |
| kind | string | `outline`, `analogy`, `recall` |
| question_id | FK questions, null | recall only |
| concept_id | FK passage_key_ideas, null | analogy only |
| language | string | copied from the passage |
| response_text | text | original, never updated |
| input_method | string | `text` or `voice` |
| raw_transcript | text, null | Dictate `transcript`, voice only |
| dictate_degraded | string, null | reason, if Dictate reported one |
| revision_of | FK self, null | |
| evaluation | JSON, null | validated evaluation |
| evaluation_status | string | `pending`, `ok`, `failed` |
| evaluation_error | string, null | error code only |
| model | string, null | |
| created_at | datetime | |

No audio is stored. `response_text` is written once. A revision is a new row.

## 6. API contract

All routes: login required, `Origin` check, scoped to the user's own sessions, JSON errors `{"error": {"code", "message", ...}}`.

| Method and path | Purpose |
|---|---|
| `GET /api/reading-sessions/{id}/activities/options` | Concepts to choose from (analogy), recall questions without options. Creates the key-ideas draft on first call. Never returns outline key ideas. |
| `POST /api/reading-sessions/{id}/transcribe` | Raw audio body, `Content-Type: audio/*`, at most 5,000,000 bytes. Returns `{text, transcript, degraded}`. Language from the passage. Stores nothing. Rate-limited per user. |
| `POST /api/reading-sessions/{id}/activities` | Body: `kind`, `text` (1 to 4,000 chars), `input_method`, `raw_transcript?`, `dictate_degraded?`, `concept_id?`, `question_id?`, `revision_of?`. Saves the attempt, then evaluates. Returns the attempt with its evaluation. |
| `POST /api/activities/{id}/evaluate` | Retry a failed evaluation. Does not change `response_text`. |
| `GET /api/reading-sessions/{id}/activities` | The user's attempts with evaluations, newest first. |

Error codes: `session_not_finished`, `language_not_verified` (and the other `LanguageError` codes), `audio_too_large`, `audio_type_unsupported`, `transcription_failed`, `transcription_degraded` (a warning field, not an error), `evaluation_unavailable`, `evaluation_invalid`, `rate_limited` (with `retry_after`).

## 7. Evaluation result (Pydantic, `extra="forbid"`)

```
Evaluation
  overall:        {level: "strong"|"adequate"|"partial"|"weak", summary: str}
  coverage:       [{key_idea_id, status: "covered"|"partial"|"missing", note}]      # outline, recall
  strengths:      [{point, quote}]            # quote must occur in the passage
  missing_concepts: [{key_idea_id, why_it_matters}]
  misconceptions: [{reader_claim, issue, passage_quote}]  # reader_claim must occur in reader text; passage_quote in passage
  unsupported:    [{reader_claim, note}]      # claims the passage neither supports nor contradicts
  suggestions:    [str]                       # 1 to 5, actionable
  structure:      {missing_connections: [str]}                                       # outline only
  analogy:        {mapping: [{reader_part, passage_part, relation_holds: bool, note}],
                   breaks_down_at: [str]}                                             # analogy only
```

Rules: no numeric score. `key_idea_id` must exist for the passage. After parsing, the backend drops any strength or misconception whose quote is not found (NFC-normalised, whitespace-collapsed) and records `dropped_ungrounded` in the stored result. If nothing grounded is left, the evaluation fails with `evaluation_invalid`. The `level` is the model's categorical judgement and is shown with its reasons, not as a score.

Known limit: a model judges meaning. The quote check blocks invented evidence; it cannot catch a wrong judgement about a real quote. This is why the plan includes a small hand-built golden set (task T9) and why evaluations stay labelled as AI feedback.

## 8. Frontend

- New route `/activities/[sessionId]` (hub), linked from the quiz result screen as an extra link, and three activity views. Plain CSS like the rest.
- `VoiceInput` component: a labelled text area (always present), a Record button, 30 s countdown with a live region, states for idle, requesting permission, recording, transcribing, error. On success it fills the text area and tells the reader to check it.
- Permission denied or no `MediaRecorder`: the Record button explains and stays disabled; typing works.
- Result view: overall, strengths, missing concepts, misconceptions, suggestions, and the reader's original text beside the feedback. Revision starts from the original text.
- The browser never sees the key or the key ideas before submitting.

## 9. Test plan

- Unit: schema validation, grounding filter, prompt builder (injection text stays inside data markers), Dictate client (request fields, `degraded`, errors, retry, limiter), language map.
- Integration (respx, no network): each endpoint, per-user isolation, CSRF, unfinished session, oversize and wrong-type audio, evaluation failure then retry keeps the original text, key-ideas draft created once.
- Regression: the full existing backend and frontend suites unchanged; a test that `quiz_attempts` and baselines are unchanged after recall attempts.
- Frontend (vitest, axe): VoiceInput states with a mocked `MediaRecorder` and `getUserMedia`, text-only path, live regions, focus.
- Golden set (T9): 6 to 8 hand-written responses per activity (strong, partial, wrong, off-topic, fabricated, injection attempt) with expected categories, run against mocks for the pipeline and offered as an owner-run live check later. Fixtures are synthetic and not native-reviewed.
- Not testable by me: real Sarvam calls, a real microphone, screen reader behaviour. These will be listed as not verified.

## 10. Documentation to update

`docs/implementation-plan.md` (Phase 5 checklist), `docs/schema.md`, `docs/architecture.md` (module boundary), new `ADR-007-active-learning-evaluation.md`, `README.md`, and every touched `context.md`.
