# content/curated
Purpose: Curated reading passages and comprehension questions, loaded into the database when the backend starts.
Contents:
- `passages.json`: 3 English and 3 Tamil passages.
- `questions.json`: 4 multiple-choice questions per passage (24). Written for Oryva from the passage text; every answer is stated in the passage. English questions are `draft`, Tamil questions `UNREVIEWED`.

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

All three Tamil passages and their questions are marked **UNREVIEWED**. A Tamil reader should compare the passages with the Project Madurai original and check the questions. Until then, Tamil baselines are provisional (the calibration screen says so).

A 1931 Tamil story collection (`kvc-0064-navathathirak-kathaigal-1931`) was also checked and rejected: its OCR has too many character errors to clean reliably.

## Rules

- Every passage records title, author, source URL and license. Only public-domain or openly licensed text.
- Do not change an `id` once used; reading sessions refer to it.
- Word and letter counts are computed by the backend (ADR-002), never written into the file.
- Minimum 50 words per passage (checked by `backend/tests/test_reading.py`).
- At least 3 passages per language for calibration, at least 4 questions per passage, correct answers in varied positions, every question refers to a known passage (checked by `backend/tests/test_quiz.py`).
- Question answers must be stated in the passage, not inferred.

Depends on: nothing. Used by: `backend/app/content.py`.
Status: In progress (Phase 3). More passages, and AI-drafted questions (Phase 4), come later.
Last updated: 2026-12-25, Phase 3.
