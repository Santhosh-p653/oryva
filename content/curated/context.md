# content/curated
Purpose: Curated reading passages and comprehension questions, loaded into the database when the backend starts.
Contents:
- `passages.json`: 38 passages across 11 languages — 8 English (`en-aesop-*`, verbatim from Project Gutenberg #19994 / Internet Archive), 3 Tamil (`ta-ponniyin-selvan-1-1-*`), and 3 each in Hindi, Bengali, Marathi, Gujarati, Punjabi, Telugu, Kannada, Malayalam, and Odia.
- `questions.json`: 4 multiple-choice questions per passage (152). Written for Oryva from the passage text; every answer is stated in the passage. English (including 5 new fables added 2026-12-28) and Tamil reviewed. The other nine languages: see below.

## Sources (all from Internet Archive)

| Passages | Source | Rights |
|---|---|---|
| `en-aesop-*` (3) | *The Aesop for Children*, pictures by Milo Winter, Rand McNally 1919. Project Gutenberg eBook #19994, mirrored at https://archive.org/details/theaesopforchild19994gut | Published 1919: public domain in the USA. Copied word for word from the plain-text file; moral lines kept, italics markers and illustration notes removed. |
| `ta-ponniyin-selvan-1-1-*` (3) | *பொன்னியின் செல்வன்*, Kalki Krishnamurthy, Part 1 Chapter 1 "ஆடித்திருநாள்". Project Madurai e-text (2003), at https://archive.org/details/PonniyinSelvan | Item marked Public Domain Mark 1.0 on Internet Archive. Project Madurai allows free distribution if credit is kept. |

## Tamil text: how it was prepared

The Internet Archive item has the Project Madurai PDF, and its text file is OCR of that PDF (Tesseract, Tamil). OCR confidence is high (about 91% of words at 91 to 100), but these fixes were made:

- Removed zero-width non-joiners (U+200C) that OCR adds after most words.
- Restored `டு` where OCR read it as `டூ` (for example `நூற்றாண்டு`, `இரண்டு`, `சோழநாட்டு`, `மட்டுமா`).
- Joined lines broken by the PDF layout, and added a space in `வருகிறது.புது`.
- In passage `-c`: restored the missing pulli in `மன்னர்களுடன்` (OCR gave `மன்னர்களுடன`), and `டு` in `படுகையாக`, `நட்டு`.

All three Tamil passages and their questions were reviewed against the Project Madurai original on 2026-12-25 and are marked `reviewed`. New Tamil content starts as `UNREVIEWED` until a Tamil reader checks it.

## Other nine languages (`<code>-original-tree|river|water`)
- Original text written for Oryva on 2026-12-26 by the coding agent: a village banyan tree, a trip across a river to a market, and the water cycle. Same three topics in each language. Not copied or translated from any published source.
- `review_status` is `reviewed` because the owner asked for it on 2026-12-26. **No native-speaker review has been done.** The `license` field of each passage says so. TODO: have a native reader of each language check passages and questions.
- Five passages (te/kn/ml water, kn/ml river) got extra sentences to reach the 50-word minimum. The added sentences do not change any answer.

A 1931 Tamil story collection (`kvc-0064-navathathirak-kathaigal-1931`) was also checked and rejected: its OCR has too many character errors to clean reliably.

## Rules

- Every passage records title, author, source URL and license. Only public-domain or openly licensed text.
- Do not change an `id` once used; reading sessions refer to it.
- Word and letter counts are computed by the backend (ADR-002), never written into the file.
- Minimum 50 words per passage (checked by `backend/tests/test_reading.py`).
- At least 3 passages per language for calibration, at least 4 questions per passage, correct answers in varied positions, every question refers to a known passage (checked by `backend/tests/test_quiz.py`).
- Question answers must be stated in the passage, not inferred.

Depends on: nothing. Used by: `backend/app/content.py`.
Status: Done for v1.0. More passages, and AI-drafted questions (Phase 4, saved as `UNREVIEWED`), come later.
Last updated: 2026-12-26.
