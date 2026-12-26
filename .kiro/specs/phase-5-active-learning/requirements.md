# Requirements Document: Phase 5, Active Learning

Status: DRAFT for owner review. No code has been written. Open decisions are in design.md, section "Decisions needed".

## Introduction

Phase 5 adds three active-learning activities after a finished reading: reverse outlining, analogy, and free recall. Each takes a typed or spoken answer, which `sarvam-105b` evaluates against the passage. Voice input uses Sarvam Dictate. All of it is additive: the reading engine, WPM, Effective WPM, quiz scoring, curated content, the language registry and question generation stay as they are.

Scope is English and Tamil, the two languages with curated passages and verified chat support (ADR-006).

## Requirements

### R1: Reverse outlining
**User story:** As a reader, I want to rebuild a passage's structure myself, so that I check what I understood.

1. WHEN a reader has a finished reading session, THE app SHALL offer an outline activity for that passage.
2. THE reader SHALL write an outline with a central idea, supporting points, and evidence or examples. THE app SHALL NOT show a model outline before the reader submits.
3. THE original outline text SHALL be stored unchanged.
4. WHEN submitted, THE evaluation SHALL report which key ideas are covered, partly covered or missing, missing connections, and misconceptions, each tied to the passage.
5. THE reader MAY revise and resubmit. A revision SHALL be a new attempt linked to the original, and both SHALL stay readable.

### R2: Analogy
**User story:** As a reader, I want to explain a concept with an analogy, so that I test whether I grasp how it works.

1. THE reader SHALL choose one concept from the passage and write an analogy in their own words.
2. THE evaluation SHALL judge whether the relations in the analogy match the relations in the passage (what causes what, what plays which role), and SHALL state where the analogy breaks down.
3. THE evaluation SHALL NOT rate an analogy as accurate because it sounds alike on the surface.
4. THE original text SHALL be stored unchanged, and revisions follow R1.5.

### R3: Active recall
**User story:** As a reader, I want to answer comprehension questions in my own words, so that I practise retrieving rather than recognising.

1. THE app SHALL offer each reviewed curated question of the passage as an open question, without its options.
2. THE evaluation SHALL use the passage and the question's correct option as the reference.
3. Recall attempts SHALL NOT change quiz accuracy, Effective WPM or baselines.

### R4: Voice input through Dictate
**User story:** As a reader, I want to answer by speaking, so that I can respond without typing.

1. Every activity SHALL offer a text box. Voice SHALL be optional and the activity SHALL work with no microphone.
2. WHEN the reader records, THE browser SHALL send the clip to our backend, which calls Sarvam Dictate. THE key SHALL NOT reach the browser.
3. THE recognised text SHALL appear in the text box for the reader to edit. Nothing SHALL be submitted for evaluation until the reader presses Submit.
4. THE app SHALL handle: microphone permission denied, no microphone or no `MediaRecorder`, recording failure, clip over 30 s, transcription error, and Dictate `degraded`. Each SHALL show a clear message in a live region and leave the text box usable.
5. THE backend SHALL NOT store audio. It SHALL keep the transcript only when the reader submits.
6. THE recording language SHALL come from the passage's stored language, not from the client.

### R5: Structured, grounded evaluation
1. THE evaluation SHALL return: overall assessment (a level and a summary), strengths, missing concepts, misconceptions, and actionable suggestions. For analogies it SHALL also return the relation mapping and where it breaks.
2. THE app SHALL NOT use a single similarity score as the measure of comprehension.
3. THE backend SHALL validate the model reply against a strict schema. A strength or misconception SHALL carry a quote, and THE backend SHALL check that the quote appears in the passage (or, for a reader claim, in the reader's text). Items that fail SHALL be removed and counted, and a reply left empty by this SHALL be treated as a failure.
4. A reader claim that the passage does not support SHALL be reported as unsupported, never as a strength.
5. Feedback SHALL be in the passage's language. A language that is not available in the registry SHALL return the existing structured `LanguageError`.
6. Passage and reader text SHALL be sent as data, and the prompt SHALL tell the model to ignore instructions inside them.

### R6: Reliability and security
1. Sarvam calls SHALL go through `backend/app/ai/sarvam/` only, reusing the existing limiter, retry policy, error mapping and usage records.
2. Timeouts, 429 with `Retry-After`, 5xx, and malformed or truncated replies SHALL end in a structured error with `public_message`, never provider text.
3. IF evaluation fails, THEN the reader's submitted text SHALL already be saved, and THE reader SHALL be able to retry without retyping.
4. Endpoints SHALL require login, check `Origin`, be per-user (a user cannot read another's attempts), and be rate-limited.
5. Logs SHALL NOT contain prompts, reader text, transcripts, audio or the key.

### R7: Preservation
1. THE change SHALL NOT edit `text_metrics.py`, `quiz.py`, `content.py`, reading and quiz routes, `languages/registry.py`, or `question_generation.py`.
2. THE passages SHALL NOT be translated.
3. All existing backend and frontend tests SHALL pass unchanged.

### R8: Accessibility (AGENTS.md rule 16)
Every control has a visible label. Passages and spoken or typed answers carry `lang`. Focus moves to each new step heading. Recording state, transcription results, evaluation results and errors use live regions. Everything works by keyboard.

## Definition of done
R1 to R8 verified by tests that were run, with results reported. Anything not run (real Sarvam calls, real microphone, screen reader) is listed as not verified.
