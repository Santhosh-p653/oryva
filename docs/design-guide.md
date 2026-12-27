# Design Guide

> Draft. Colors and fonts below are proposals. Change a token here and every UI follows. This file owns the design tokens; `ui-style-guide.md` uses them and does not redefine them.

## Brand direction

Calm, focused and trustworthy. The interface must stay out of the way of reading. Color marks actions and feedback, never decoration around the passage.

## Color choices

| Role | Name | Hex | Use |
|---|---|---|---|
| **First color (primary)** | Oryva Indigo | `#4F46E5` | Primary buttons, links, active states, focus ring |
| **Second color (secondary)** | Oryva Teal | `#0F766E` | Secondary actions, progress, positive accents |

White text on Indigo has a contrast ratio of about 6.3:1. White text on Teal has about 5.5:1. Both pass WCAG AA for body text.

### Color tokens

Updated 2026-12-27 (frontend UX pass): the indigo accent stays; neutrals move to a slightly warmer stone scale, and cards sit on white above a warm off-white page.

| Token | Light | Dark | Purpose |
|---|---|---|---|
| `--color-primary` | `#4F46E5` | `#818CF8` | Main brand and actions |
| `--color-primary-hover` | `#4338CA` | `#A5B4FC` | Hover |
| `--color-primary-subtle` | `#EEF2FF` | `#1E1B4B` | Tinted backgrounds |
| `--color-secondary` | `#0F766E` | `#2DD4BF` | Secondary brand |
| `--color-secondary-subtle` | `#F0FDFA` | `#042F2E` | Tinted backgrounds |
| `--color-bg` | `#FAF9F7` | `#0C0A09` | Page background (warm) |
| `--color-surface` | `#FFFFFF` | `#1C1917` | Cards, panels, header |
| `--color-surface-sunken` | `#F3F1EE` | `#141210` | Inset areas: metric tiles, inputs on cards |
| `--color-border` | `#E7E4DF` | `#2E2A27` | Dividers, outlines |
| `--color-text` | `#1C1917` | `#E7E5E4` | Body text |
| `--color-text-muted` | `#57534E` | `#A8A29E` | Secondary text |
| `--color-success` | `#15803D` | `#4ADE80` | Correct answer, goal met |
| `--color-warning` | `#B45309` | `#FBBF24` | Caution |
| `--color-danger` | `#B91C1C` | `#F87171` | Wrong answer, errors |

Every text pair is checked for at least 4.5:1 in `frontend/src/lib/contrast.ts` (run by `lib.test.ts`). Measured ratios for the new pairs:

| Pair | Ratio |
|---|---|
| Text `#1C1917` on bg `#FAF9F7` (light) | 16.6:1 |
| Muted `#57534E` on bg `#FAF9F7` / surface `#FFFFFF` / sunken `#F3F1EE` | 7.2 / 7.6 / 6.7:1 |
| Primary `#4F46E5` on bg `#FAF9F7` / sunken `#F3F1EE` | 6.0 / 5.6:1 |
| Text `#1C1917` on primary-subtle `#EEF2FF` (hero gradient start) | 15.7:1 |
| Text `#E7E5E4` on bg `#0C0A09` (dark) | 15.9:1 |
| Muted `#A8A29E` on bg `#0C0A09` / surface `#1C1917` / sunken `#141210` | 7.9 / 6.7 / 7.5:1 |
| Primary `#818CF8` on surface `#1C1917` | 5.6:1 |
| Text `#E7E5E4` on primary-subtle `#1E1B4B` (dark hero start) | 13.3:1 |

The test file is the source of truth for the numbers; the table rounds them.

Rules:
- Never use color alone to show meaning. Pair it with an icon or text.
- Use `--color-secondary` as a fill or border. For small text on white, it passes; on tinted backgrounds, check contrast first.

### Gradient (home page hero only)

| Token | Light | Dark |
|---|---|---|
| `--gradient-hero` | `linear-gradient(160deg, #EEF2FF 0%, #FAF9F7 70%)` | `linear-gradient(160deg, #1E1B4B 0%, #0C0A09 70%)` |

Use it once, behind the home page hero. Never behind passage text, and never in the app.

## Typography tokens

| Token | Value |
|---|---|
| `--font-ui` | Inter (self-hosted by `next/font`, Latin subset, with a size-adjusted local fallback so text does not shift when it loads), then `system-ui` and the Indic system fonts |
| `--font-reading` | `Literata, Georgia, serif` |
| `--font-tamil` | `"Noto Sans Tamil", "Noto Serif Tamil", sans-serif` |
| `--font-mono` | `"JetBrains Mono", ui-monospace, monospace` |

| Token | Size / line height | Use |
|---|---|---|
| `--text-xs` | 12px / 16px | Captions |
| `--text-sm` | 14px / 20px | Secondary UI |
| `--text-base` | 16px / 24px | UI body |
| `--text-lg` | 18px / 28px | Lead text |
| `--text-xl` | 24px / 32px | Section titles (h2) |
| `--text-2xl` | 32px / 40px | Page titles (h1) on small screens |
| `--text-3xl` | 40px / 48px | Page titles (h1) from 640px |
| `--text-display` | 44px to 60px (fluid) / 1.08 | Home page hero heading only |
| `--text-reading` | 20px / 34px (user adjustable 16 to 28px) | Passage text |

Headings use weight 700 and letter spacing -0.02em (h1) or -0.01em (h2).

Tamil text needs more line height than Latin text. Use at least 1.8 for Tamil passages.

## Spacing, radius, elevation, motion

| Token | Value |
|---|---|
| `--space-1` to `--space-8` | 4, 8, 12, 16, 24, 32, 48, 64 px |
| `--radius-sm` / `--radius-md` / `--radius-lg` | 6 / 10 / 16 px |
| `--shadow-sm` | `0 1px 2px rgb(28 25 23 / 0.06)` |
| `--shadow-md` | `0 4px 12px rgb(28 25 23 / 0.08)` |
| `--shadow-card` | `0 1px 2px rgb(28 25 23 / 0.04), 0 6px 20px rgb(28 25 23 / 0.06)` (dark: `0 1px 2px rgb(0 0 0 / 0.5)`) |
| `--page-width` | `1120px` maximum width of the app and public pages |
| `--duration-fast` / `--duration-base` | 120ms / 200ms |
| `--ease` | `cubic-bezier(0.2, 0, 0, 1)` |
| `--reading-width` | `68ch` maximum passage width |

Honor `prefers-reduced-motion`: replace animation with instant changes.

## Active learning and voice (Phase 5)

Uses the tokens above; no new colors. Rules in [ADR-007](adr/ADR-007-active-learning-evaluation.md).

- **Text first, voice optional.** Every answer has a labelled text box that always works. The Record button sits under it, says what it records ("Speak your answer for Central idea"), and is disabled with a written reason when there is no microphone, no recording support or no voice for the language.
- **Recording state in words.** While recording, the button reads "Stop recording (N s left)". It stops by itself at 28 s. Start, stop, transcription done and errors are announced in a live region; the countdown is not announced every second.
- **Reader stays in control.** Transcribed text is added to the box with the message "Check and correct it before you submit". Nothing is submitted until the reader presses Submit. If Dictate could not tidy the text, the message says so.
- **Errors keep the work.** Microphone blocked, no microphone, failed recording, unusable format, no speech heard, and transcription failure each have a plain message and leave the typed text untouched. A failed evaluation says the answer is saved and offers "Try getting feedback again".
- **Feedback without a score.** Show a level in words (Strong understanding, Good understanding with gaps, Partial understanding, Needs another look), never a number or percentage. Order: the reader's original answer, level and summary, what you understood (with passage quotes as `blockquote`), key ideas covered, partly covered or missing (text tag plus color, never color alone), missing ideas, missing connections, misunderstandings, not in the passage, analogy mapping table, where the analogy breaks down, what to try next.
- **Honesty notes.** Say that key ideas were drafted by AI and not reviewed yet, that feedback is AI feedback checked against the passage, when points were removed for bad quotes, and when the level was lowered.
- **Language.** Passages, answers, quotes and AI feedback carry the passage's `lang`; UI labels stay in the UI language. Tamil answer boxes use line height 1.8.
- **Focus.** Choosing an activity moves focus to its heading; submitting moves focus to the feedback heading. Earlier answers are listed in closed `details` elements with smaller headings, and the answer on screen is not repeated there.

## Icons

`lucide-react`, outline style, stroke 1.75, at 20px beside button and nav labels and 24px beside section headings and in metric tiles. Icons are decorative (`aria-hidden`) and always sit next to a text label.

## Open decisions

- Final brand colors and logo: the user to confirm.
- Whether to ship dark mode in Phase 1 (tokens are ready either way).
