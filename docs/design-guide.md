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

| Token | Light | Dark | Purpose |
|---|---|---|---|
| `--color-primary` | `#4F46E5` | `#818CF8` | Main brand and actions |
| `--color-primary-hover` | `#4338CA` | `#A5B4FC` | Hover |
| `--color-primary-subtle` | `#EEF2FF` | `#1E1B4B` | Tinted backgrounds |
| `--color-secondary` | `#0F766E` | `#2DD4BF` | Secondary brand |
| `--color-secondary-subtle` | `#F0FDFA` | `#042F2E` | Tinted backgrounds |
| `--color-bg` | `#FFFFFF` | `#0B0F19` | Page background |
| `--color-surface` | `#F8FAFC` | `#111827` | Cards, panels |
| `--color-border` | `#E2E8F0` | `#1F2937` | Dividers, outlines |
| `--color-text` | `#0F172A` | `#E5E7EB` | Body text |
| `--color-text-muted` | `#475569` | `#9CA3AF` | Secondary text |
| `--color-success` | `#15803D` | `#4ADE80` | Correct answer, goal met |
| `--color-warning` | `#B45309` | `#FBBF24` | Caution |
| `--color-danger` | `#B91C1C` | `#F87171` | Wrong answer, errors |

Rules:
- Never use color alone to show meaning. Pair it with an icon or text.
- Use `--color-secondary` as a fill or border. For small text on white, it passes; on tinted backgrounds, check contrast first.

## Typography tokens

| Token | Value |
|---|---|
| `--font-ui` | `Inter, system-ui, sans-serif` |
| `--font-reading` | `Literata, Georgia, serif` |
| `--font-tamil` | `"Noto Sans Tamil", "Noto Serif Tamil", sans-serif` |
| `--font-mono` | `"JetBrains Mono", ui-monospace, monospace` |

| Token | Size / line height | Use |
|---|---|---|
| `--text-xs` | 12px / 16px | Captions |
| `--text-sm` | 14px / 20px | Secondary UI |
| `--text-base` | 16px / 24px | UI body |
| `--text-lg` | 18px / 28px | Lead text |
| `--text-xl` | 24px / 32px | Section titles |
| `--text-2xl` | 32px / 40px | Page titles |
| `--text-reading` | 20px / 34px (user adjustable 16 to 28px) | Passage text |

Tamil text needs more line height than Latin text. Use at least 1.8 for Tamil passages.

## Spacing, radius, elevation, motion

| Token | Value |
|---|---|
| `--space-1` to `--space-8` | 4, 8, 12, 16, 24, 32, 48, 64 px |
| `--radius-sm` / `--radius-md` / `--radius-lg` | 6 / 10 / 16 px |
| `--shadow-sm` | `0 1px 2px rgb(0 0 0 / 0.06)` |
| `--shadow-md` | `0 4px 12px rgb(0 0 0 / 0.08)` |
| `--duration-fast` / `--duration-base` | 120ms / 200ms |
| `--ease` | `cubic-bezier(0.2, 0, 0, 1)` |
| `--reading-width` | `68ch` maximum passage width |

Honor `prefers-reduced-motion`: replace animation with instant changes.

## Open decisions

- Final brand colors and logo: the user to confirm.
- Whether to ship dark mode in Phase 1 (tokens are ready either way).
