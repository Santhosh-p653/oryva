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
- `ActivityHub.tsx`: Phase 5 reverse outline, analogy and recall after a finished reading, with optional voice input.
- `VoiceInput.tsx`: text box with optional recording; the clip goes to our server for Dictate (under its 30-second limit).
- `EvaluationView.tsx`: structured feedback beside the reader's original answer; listen to it (Bulbul) or show it in the support language (Mayura).
- `ListenControl.tsx`: starts a listening session or fetches feedback audio, then plays the audio chunks.
- `TranslatePanel.tsx`: translates one selected sentence into the support language (Mayura); any use marks the session assisted, which keeps it out of baselines.
- `OralReading.tsx`: the reader reads the whole passage aloud; Saaras transcribes it in a batch job. Oral WPM is its own number and never changes silent-reading WPM or the baseline.
- `GeneratedQuestions.tsx`: AI-drafted questions, each labelled with its model. UNREVIEWED; never part of the quiz, accuracy, Effective WPM or the baseline.
- `SamvaadVoiceAssistant.tsx`: native Oryva Voice Assistant powered by `@sarvam/voice-agents-sdk/browser` (`ConversationAgent` + `BrowserAudioInterface`), using `/api/sarvam/` server-side signed-URL proxy. Tamil-first with Tanglish and English modes, live transcripts, listening/speaking indicators, mute, stop, reconnect, HTTPS/permission/error handling.
- `SamvaadVoiceAssistant.test.tsx`: mock SDK tests and axe check for `SamvaadVoiceAssistant`.
- `ScanTransliterateTool.tsx`: stateless upload/parse (Document AI), snippet transliteration (Transliterate), `SamvaadVoiceAssistant`, and `ContentStudioDubTool`. Files are not saved; metrics and baselines are untouched.
- `ScanTransliterateTool.test.tsx`: mock tests and axe check for `ScanTransliterateTool`.
- `ContentStudioDubTool.tsx`: stateless Sarvam Content Studio / Dubbing card (upload video/audio up to 25 MB, pick source/target among 12 languages including Odia `or-IN` and Assamese `as-IN`, pick video/audio/SRT exports, poll status, show download links).
- `ContentStudioDubTool.test.tsx`: mock tests and axe check for `ContentStudioDubTool`.
- `DailyNewsReader.tsx`: public Daily Newspaper RSS reader (today/yesterday headlines, section filter tabs, A−/A+ senior-friendly text size controls, vocabulary chips, attribution links).
- `DailyNewsReader.test.tsx`: mock tests and axe check for `DailyNewsReader`.
- `activities.test.tsx`: voice input, evaluation view and activity hub tests.
- `aiProducts.test.tsx`: translate panel, listen control and generated-question tests, with axe checks.
- `AppShell.tsx`: signed-in frame: header with logo, nav (Read `/read`, Practice `/calibrate` and activities, Scan `/tools/scan`, Progress `/dashboard`, Settings) with `aria-current`, account menu with log out, footer. Hidden in focus mode.
- `FocusMode.tsx`: context and `useFocusMode(on)` that hide the frame while a passage is read.
- `FocusBar.tsx`: thin bar during reading: title, progress (words shown in RSVP, page position in paragraph), shortcut hint, Exit reading.
- `PublicShell.tsx`: header and footer for the public and sign-in pages.
- `Logo.tsx`: wordmark with a decorative mark.
- `Skeleton.tsx`: `PageSkeleton` and `SectionSkeleton` placeholders with a hidden "Loading" status.
- `DashboardHome.tsx`: next-step card (calibrate or continue), last 5 readings, baselines.
- `LibraryBrowser.tsx`: library filters (length, source) from the query string and the passage list with anchors.
- `JsonLd.tsx`: escaped JSON-LD script tag.
- `ux.test.tsx`: keyboard shortcuts, focus bar, passage cards, dashboard next step, public pages (headings, JSON-LD, axe).
Depends on: `src/lib`, `lucide-react` (icons).
Used by: `src/app`.
Rules: Every control labelled; errors linked with `aria-describedby`. Icons are `aria-hidden` and sit beside a text label.
Status: Phases 1 to 5, the Sarvam product UI and the frontend UX pass (2026-12-27) built.
Last updated: 2026-12-27.
