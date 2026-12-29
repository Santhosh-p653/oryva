# Idea

## Vision

Oryva helps readers build faster, deeper, more durable reading habits across **English and 10 Indian languages**—never trading understanding for speed. Every session ties reading speed to comprehension through one honest metric: **Effective WPM**.

## Tagline

*Read Faster. Understand Deeper. Remember Longer.*

## Core loop

1. **Read** a passage in paragraph mode (natural flow, WPM labelled an estimate) or RSVP mode (one word at a time, WPM measured), with pause-aware timing and comfortable typography.
2. **Check understanding** with server-scored comprehension questions immediately after reading.
3. **Measure honestly** with **Effective WPM** (`WPM × accuracy`) and compare paragraph practice against your own 3-passage **personal baseline** in that language.

4. **Strengthen recall & access** through optional active learning (reverse outline, analogy, recall with grounded feedback), voice support (Dictate, Bulbul read-aloud, Saaras oral reading, Samvaad live voice agent), translation (Mayura), transliteration, and document scanning (Document AI).

## Product principles

- **Comprehension always counts alongside speed.** No raw-WPM vanity metrics.
- **Compare against yourself, fairly.** Baselines are per user, per language, from 3 distinct paragraph readings. Assisted readings never count toward baselines.
- **Built for Indian scripts from day one.** NFC normalization, script-aware word/grapheme counts ([ADR-002](adr/ADR-002-word-counting-and-wpm.md)), system Indic font stacks, and proper `lang` tags.
- **Fast, accessible, voice-ready UI.** Advance page loading (skeletons, lazy chunks, middleware redirects), keyboard shortcuts, screen-reader live regions, focus management, and high-contrast light/dark themes.
- **Strict credential safety.** Only `backend/app/config.py` reads `SARVAM_API_KEY`; only `backend/app/ai/sarvam/` calls Sarvam; the browser never receives the key.
- **Feedback-driven iteration.** Real early feedback from grandma, mom, and girlfriend shaped performance, voice, and document scanning ([case-study.md](case-study.md)).

## Sarvam AI integration model

Oryva uses Sarvam AI as its unified Indian-language AI layer across **10 capabilities** (see [README.md](../README.md#sarvam-ai-integrations) and [ADR-008](adr/ADR-008-sarvam-products.md)):
- **Reasoning & checks:** `sarvam-105b`, optional open-weight models (`glm5.3-flash`, `deepseekv4.1-flash-1214`), and `sarvam-prism`.
- **Voice & speech:** Dictate (`/v2/dictate`), Bulbul (`bulbul:v4-flash`), Saaras v4 batch (`saaras:v4`), and **Sarvam Voice Agents (Samvaad)** via the official browser SDK and a server-side signed-URL proxy.
- **Language & documents:** Mayura (`mayura:v1`), Transliterate (`/transliterate`), and Document AI Parse (`/doc-ai/v1/job/parse`).

The core reading, quiz, and baseline app starts and works cleanly even without `SARVAM_API_KEY`; only AI features report "not configured."

## Risks & honest guardrails

- **Short-passage quiz noise:** mitigated with 4 questions per curated passage, 3-passage median baselines, and ongoing offline evals (`eval/`).
- **Cross-script word counting:** Tamil and other Indic scripts differ from English (agglutination, grapheme clusters); handled explicitly in [ADR-002](adr/ADR-002-word-counting-and-wpm.md).
- **AI grounding & hallucinations:** active-learning feedback drops ungrounded quotes and uses no numeric score ([ADR-007](adr/ADR-007-active-learning-evaluation.md)); drafted questions must pass evidence + Prism checks and stay `UNREVIEWED` ([ADR-008](adr/ADR-008-sarvam-products.md)).
- **Live verification gap:** only `sarvam-105b` chat and the 11-language probe have owner-reported live runs; remaining Sarvam services await live verification before production claims.
- **Realistic expectations:** cognitive reading limits apply—Oryva avoids exaggerated speed-reading promises.
