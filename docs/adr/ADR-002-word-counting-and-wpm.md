# ADR-002: Word counting and WPM

Status: Accepted (Phase 2). Date: 2026-12-25. Implemented in `backend/app/text_metrics.py`.

## Context

WPM is only meaningful if "word" and "minute" are defined the same way every time. English and Tamil split text differently: Tamil is agglutinative, so one whitespace-separated token often carries what English spreads over several words.

## Decision

**Normalization.** Text is NFC-normalized and zero-width characters (U+200B, U+200C, U+200D, U+2060, U+FEFF) are removed before counting. Curated passages are stored already normalized.

**English.** A word is a whitespace-separated token that contains at least one letter, mark or number (Unicode categories L, M, N). Standalone punctuation such as "-" or "--" is not a word. Hyphenated words ("tip-toes") count as one, because only whitespace splits.

**Tamil.**
- Primary unit: the same whitespace-token rule. This is what WPM uses.
- Secondary cross-check: a Tamil letter count, one per letter (vowel, consonant or consonant-vowel). Each Tamil letter has exactly one base character of category `Lo`; vowel signs and the pulli are combining marks. Counting those base characters gives the letter count. This is stored as `passages.letter_count` and is not used for WPM yet.
- Standard library only (`unicodedata`). A full grapheme segmentation library is not needed for this rule, so no dependency was added.

**No cross-language comparison.** English WPM and Tamil WPM are never compared or combined. Baselines (Phase 3) are stored per user per language.

**Time.**
- Active time excludes pauses. The timer stops on Pause and when the browser tab is hidden.
- Paragraph mode: WPM = passage word count / active minutes. The reader may not have read every word, so the result is labelled an estimate (`wpm_is_estimate = true`).
- RSVP mode: each word is shown for a fixed 60 000 / pace ms. WPM = words shown / active minutes. This is measured, not estimated.
- Server checks: active time is 1 s to 4 h, and not more than the time since the session started plus 2 s tolerance. RSVP words shown cannot exceed the passage word count.

## Consequences

- Tamil WPM numbers will look lower than English ones for the same reading effort. This is expected and is why there is no cross-language comparison.
- Paragraph WPM rewards skimming; comprehension questions (Phase 3 and 4) are needed before Effective WPM is reported.
- If Tamil readers or reviewers find the whitespace unit misleading, a later ADR can switch the primary unit to letters, using the stored `letter_count`.

## Addendum (2026-12-26): all 11 languages
- **Words.** The whitespace-token rule above applies unchanged to Hindi, Marathi, Bengali, Telugu, Kannada, Malayalam, Gujarati, Punjabi and Odia. The danda (U+0964, U+0965) is punctuation, so a standalone danda is not a word. Indic digits (category Nd) count as word characters.
- **Letters.** passages.letter_count is the Tamil base-character count for 	a (unchanged), NULL for en, and for the other nine languages the number of extended grapheme clusters that contain a letter (	ext_metrics.grapheme_count). Conjuncts such as क्ष form one cluster. It is a secondary figure, not used for WPM, and is not comparable across languages.
- **Dependency.** Grapheme segmentation uses the egex package (approved by the user, 2026-12-26) because the standard library has no \X.
- **Baselines.** Still per user per language. No cross-language comparison.
