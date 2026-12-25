# frontend/src/components
Purpose: UI components.
Contents:
- `AuthForm.tsx`: login and register form with field-linked errors.
- `Field.tsx`: labelled input with hint and error.
- `RequireAuth.tsx`: client guard; redirects to `/login`, applies theme.
- `OnboardingWizard.tsx`: language and goal, reading comfort, pace.
- `SettingsForm.tsx`: settings page with save and reset.
- `TypographyControls.tsx`, `TypographyPreview.tsx`: typography inputs and live preview.
- `PassagePicker.tsx`: list passages by language, choose a mode.
- `ReadingSession.tsx`: loads a passage and its questions, starts a practice or calibration session, then reading, quiz and result. Shows the source and license.
- `QuizForm.tsx`: one question at a time, native radio buttons in a fieldset, focus moves to each question.
- `QuizResultCard.tsx`: accuracy, Effective WPM, change against the baseline (marked early), calibration progress, answer review.
- `CalibrationStart.tsx`: calibration explanation and progress for one language, link to the next passage.
- `BaselineSummary.tsx`: baselines per language on the dashboard.
- `ParagraphReader.tsx`: whole passage; text hidden until Start; Pause and tab-hide stop the timer.
- `RsvpReader.tsx`: one word at a time at a fixed pace; Space toggles play; the changing word is `aria-hidden`.
- `ReadingResultCard.tsx`: WPM, words, active time; paragraph WPM labelled an estimate.
- `screens.test.tsx`: form, redirect, preview and axe tests.
- `reading.test.tsx`: timer, paragraph and RSVP readers, result card, axe tests.
- `quiz.test.tsx`: quiz form, quiz result, calibration start, baseline summary, full reading-to-quiz flow, axe tests.
Depends on: `src/lib`.
Used by: `src/app`.
Rules: Every control labelled; errors linked with `aria-describedby`.
Status: In progress (Phase 3).
Last updated: 2026-12-25, Phase 3.
