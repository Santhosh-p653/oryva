# frontend/src/components
Purpose: UI components.
Contents:
- `AuthForm.tsx`: login and register form with field-linked errors.
- `Field.tsx`: labelled input with hint and error.
- `RequireAuth.tsx`: client guard; redirects to `/login`, applies theme.
- `OnboardingWizard.tsx`: language and goal, reading comfort, pace.
- `SettingsForm.tsx`: settings page with save and reset.
- `TypographyControls.tsx`, `TypographyPreview.tsx`: typography inputs and live preview.
- `screens.test.tsx`: form, redirect, preview and axe tests.
Depends on: `src/lib`.
Used by: `src/app`.
Rules: Every control labelled; errors linked with `aria-describedby`.
Status: In progress (Phase 1).
Last updated: 2026-12-25, Phase 1.
