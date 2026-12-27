# UI Style Guide

> Draft. Uses the tokens in [design-guide.md](design-guide.md). Do not redefine token values here.

## Principles

1. **Reading first.** The passage is the largest, calmest element on screen.
2. **One primary action per screen.** Use the primary color once.
3. **Honest feedback.** Show real numbers. No fake celebration or streak pressure.
4. **Accessible by default.** Keyboard, screen readers, contrast, and reduced motion.
5. **Bilingual.** Every screen works in English and Tamil.

## Layout

- Mobile first. Breakpoints: 640, 768, 1024, 1280 px.
- Reading view: single centered column, `--reading-width`, generous margins.
- Spacing uses the `--space-*` scale only.
- During reading, hide navigation and secondary panels.

## Components

| Component | Rules |
|---|---|
| Primary button | `--color-primary` fill, white text, `--radius-md`. One per view. |
| Secondary button | `--color-secondary` outline or fill. |
| Text button | No fill, primary text. For low-emphasis actions. |
| Card | `--color-surface`, 1px `--color-border`, `--radius-lg`. |
| Input | 44px minimum height, visible label, error text under the field. |
| Quiz option | Large tap target (48px), selected state uses primary border plus a check icon. |
| Progress bar | Secondary color fill, with numeric label. |
| Metric tile | Large number, small label, optional delta against baseline. |
| Toast | Bottom center, auto-dismiss after 5 seconds, never covers the passage. |

States for every interactive element: default, hover, focus-visible, active, disabled, loading.

## Key screens (Phase 1)

1. **Calibration:** short passages to set a baseline per language.
2. **Reading:** passage, timer hidden by default, a single "Done" button.
3. **Quiz:** one question at a time, then a summary.
4. **Results:** WPM, accuracy, Effective WPM, and change against baseline.

## Content and tone

- Plain, direct and encouraging. No hype.
- Numbers carry units: "212 WPM", "80% accuracy".
- Error messages say what happened and what to do next.
- Never show the API key or raw provider errors to users.

## Accessibility checklist

- [ ] Text contrast at least 4.5:1, large text 3:1
- [ ] Visible focus ring: 2px `--color-primary` with 2px offset
- [ ] All controls reachable and usable by keyboard
- [ ] Touch targets at least 44 by 44 px
- [ ] Correct `lang` attribute (`en`, `ta`) on passages
- [ ] Meaning never conveyed by color alone
- [ ] Reduced motion respected
- [ ] Text resizes to 200% without loss of content

## App frame and page layout (2026-12-27)

- **Signed-in pages** sit in `AppShell`: header with the logo (to `/dashboard`), navigation **Read** (`/read`), **Practice** (`/calibrate` and activities), **Progress** (`/dashboard`), **Settings**, and an Account menu with Log out. The current page has `aria-current="page"`, a tinted background, bold text and an underline.
- **Public pages** (`/`, `/library`, `/privacy`, login, register) use `PublicShell`.
- **Pages are left-aligned** inside a centred column of `--page-width`; forms stay at most 760px wide. Cards are panels inside a page, not the page itself.
- **Focus mode:** while a passage is on screen, the header and footer are hidden. A thin focus bar shows the title, progress, the shortcut hint and **Exit reading**.
- **Shortcuts:** Space starts, pauses and resumes; in one-word mode the arrow keys change the pace by 10 WPM while paused. Shortcuts never fire while a field, button or link has focus.
- **Loading:** skeleton blocks plus a hidden "Loading" status, never a blank screen.
- **Results:** three metric tiles (speed, comprehension, Effective WPM), then one primary next action: the quiz, then activities, then another passage. Assisted readings carry a badge saying they are not compared with the baseline.
- **Empty states** explain what will appear and offer one action.

## Iconography

One outline icon set (for example Lucide), 20px and 24px sizes, stroke 1.75. Icons accompany text labels except for universally known ones.
