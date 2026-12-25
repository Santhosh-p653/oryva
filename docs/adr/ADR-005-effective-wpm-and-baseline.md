# ADR-005: Effective WPM and baseline calibration

Status: Accepted for Phase 3, formula to be confirmed by the owner. Date: 2026-12-25. Implemented in `backend/app/quiz.py` and the quiz routes in `backend/app/main.py`.

## Context

WPM alone rewards skimming. Oryva reports one number that combines speed and understanding, and compares each reader with their own starting point per language (ADR-002 forbids cross-language comparison).

## Decision

**Quiz**
- Each curated passage has multiple-choice questions (`content/curated/questions.json`, 4 per passage now).
- One immediate quiz per finished reading session. The reader must answer every question of the passage. The answer key is sent only after submitting.
- Accuracy = correct answers / questions.

**Effective WPM = WPM × accuracy**, rounded to 0.1. Example: 240 WPM with 3 of 4 correct gives 180 Effective WPM. This was the working formula in `architecture.md` (marked TODO there). **The owner should confirm it against the brief.** Changing it later needs only `quiz.effective_wpm` and a recalculation of stored values.

**Calibration**
- A calibration reading uses paragraph mode only. In RSVP the pace is chosen by the reader, so its WPM measures the setting, not the reader.
- Only passages with questions can be used.
- A baseline needs **3 different passages** in the same language. For each passage the newest calibration quiz counts. Of those, the 3 most recently calibrated passages are used.
- Baseline WPM = median, baseline Effective WPM = median, baseline accuracy = mean. The median keeps one distracted reading from moving the baseline much.
- The baseline is updated after every calibration quiz once 3 passages are done, so recalibrating replaces it gradually.
- Stored per user per language (`baselines`, unique on user and language).

**Controlled comparison**
- The change against the baseline (`change_vs_baseline_percent` on Effective WPM) is shown only for practice readings in paragraph mode, in the same language. RSVP results are shown without a comparison.
- Passage difficulty is not controlled yet: all current passages are short narrative text. A `difficulty` field is planned before more varied content is added.

## Consequences

- With 3 English and 3 Tamil passages, a reader who has calibrated has already seen every passage. Practice comparisons on a passage already read will look better than they are. More passages are needed before comparisons are trusted. This is flagged in the UI text as "early".
- Four questions per passage make accuracy move in steps of 25%. More questions per passage (Phase 4 generation) will smooth this.
- Tamil questions are `UNREVIEWED`; Tamil baselines should be treated as provisional until a Tamil reader checks them.
