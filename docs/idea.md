# Idea

> Draft. The vision, tagline and the eight techniques come from the user's brief, which is not in the repo. Items marked TODO need the user's text. Nothing here is invented to fill them.

## Vision

Oryva trains people to read faster without losing understanding. It measures speed and comprehension together and reports one honest number, Effective WPM.

## Tagline

TODO: from the brief.

## Core loop

1. Reader reads a passage; the app records reading time and computes WPM.
2. Reader answers multiple-choice questions on the passage; the app computes MCQ accuracy.
3. The app combines both into Effective WPM and compares it with the reader's calibrated baseline.
4. Cognitive training exercises and personalisation adapt to the results.

## Techniques

TODO: eight techniques with MVP marking, from the brief.

## Target users

TODO: from the brief. Working assumption: English and Tamil readers.

## Product principles

- Comprehension always counts alongside speed.
- Compare a reader with their own baseline, under controlled conditions.
- Honest metrics. No inflated scores.
- The API key never reaches the frontend, logs or git.

## Sarvam requirement

AI features use Sarvam. Only `backend/app/ai/sarvam/` talks to Sarvam. The key is read only through `backend/app/config.py`. The app starts without a key; only AI features report "not configured".

## Idea check

Strengths: a clear metric (Effective WPM) that resists the usual speed-reading trick of skimming; per-reader baselines; a real gap in Tamil support.

Risks to resolve:
- MCQ accuracy can be gamed or noisy on short passages. Needs enough questions and passage-difficulty control.
- Effective WPM must be defined precisely before any code (see `architecture.md`).
- Counting words in Tamil differs from English (agglutination). ADR-002 is planned for this.
- AI-generated questions need validation; quality depends on Sarvam output.
- Gains in speed-reading are limited by real cognitive bounds. Avoid marketing claims beyond what evals show (`eval/`).
