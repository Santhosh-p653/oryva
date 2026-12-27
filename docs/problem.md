# Problem

## Problem statement

Most speed-reading tools reward how fast a reader's eyes move and ignore whether anything was actually understood. Skimming at 600 words per minute while retaining nothing is not reading—yet mainstream trainers rarely tie speed to comprehension, rarely support Indian languages with different scripts and word structures, and rarely respect how real families read, listen, and import material on everyday devices.

## Who is affected

- **Students, professionals, and self-learners** reading dense material in English or Indian languages (Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, and Odia).
- **Multilingual and voice-first readers** who benefit from hearing passages aloud, translating tricky sentences, transliterating unfamiliar scripts, or talking through what they read in Tamil, English, or Tanglish.
- **Everyday readers on varied devices and connections** who drop off when pages load slowly or force them to stay inside a tiny fixed library.

## What fails today

1. **Speed is divorced from comprehension.** Tools celebrate raw WPM even when recall collapses.
2. **No personal, controlled baseline.** Readers are compared against arbitrary benchmarks instead of their own starting point in the same language and mode.
3. **Poor Indian-language support.** Word counting, fonts, spacing, voice, translation, and evaluation are built primarily for English.
4. **Inflexible input and slow UX.** Rigid text-only libraries, heavy upfront page loads, and missing voice or document-scanning workflows exclude readers who would otherwise practise.
5. **Unchecked AI feedback.** Many AI wrappers invent facts, expose provider keys to the browser, or mix machine-assisted metrics into headline progress scores.

## How Oryva addresses it

Oryva combines **Effective WPM** (`WPM × quiz accuracy`), per-language **3-passage baselines**, **pause-aware reading modes** (paragraph and RSVP), **strict metric isolation** (assisted readings, listening, and oral WPM never contaminate baselines), **advance page loading** for fast startup, and **server-side Sarvam AI integrations** spanning chat, evaluation, voice, translation, transliteration, Document AI, and real-time voice agents. Real user feedback driving this evolution is documented in [case-study.md](case-study.md).

## Non-goals

- No inflated speed-reading marketing claims or clinical/medical claims about reading ability.
- No browser-side API keys or unverified AI scores disguised as objective metrics.
- No silent mixing of languages, RSVP pace, assisted readings, listening, or oral reading into silent-reading baselines.
- No replacement for long-term human review on curated passages and AI-drafted questions.
