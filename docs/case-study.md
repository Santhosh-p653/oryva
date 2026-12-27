# Case Study: How Three Pieces of Family Feedback Shaped Oryva v3.0

> Qualitative early feedback from three real people close to the project—my grandma, my mom, and my girlfriend—directly drove Oryva's performance pass, voice stack, and document-scanning features. No synthetic metrics or unverified latency claims are included here.

## Context

Oryva started as a reading speed and comprehension trainer measuring **Effective WPM** (`WPM × quiz accuracy`) against a personal baseline in English and Tamil, later expanding to 11 languages. The early versions focused on core reading mechanics (paragraph mode, RSVP mode, quizzes, calibration) and had no voice assistant, no document upload, and heavier initial page loads.

Sharing early builds at home surfaced three clear, practical gaps—each pointing directly to what real readers actually need.

---

## Feedback 1 — Grandma: "It took too long to load."

**Problem.** Waiting on pages and heavy reading components before seeing anything on screen felt slow and discouraging, especially when moving between signed-in routes.

**What changed (advance page loading & frontend performance).**
- Enabled `next dev --turbopack` for faster development rebuilds.
- Added [middleware.ts](../frontend/src/middleware.ts) to redirect visitors without a session cookie straight to `/login?next=` before loading app bundles.
- Added loading skeletons (`PageSkeleton`, `SectionSkeleton`) inside `RequireAuth` and core pages so layout appears immediately while data loads.
- Switched heavy interactive modules—`RsvpReader`, `OralReading`, `ListenControl` (`PassageListen`), and `ActivityHub` (`VoiceInput`)—to lazy loading via `next/dynamic`.
- Loaded `Inter` through `next/font` with an adjusted fallback to reduce layout shift and font waiting.
- Kept public pages (`/`, `/library`, `/privacy`) lightweight and indexable with clean metadata, `robots.ts`, `sitemap.ts`, and JSON-LD.

**Result & honesty note.** Routes render immediate structure while heavier interactive controls load on demand. Formal Lighthouse scores and before/after network timings have not been recorded yet in this repository.

---

## Feedback 2 — Mom: "A voice feature would be good."

**Problem.** Typing answers after reading—and reading long passages silently on a screen—left out readers who prefer speaking and listening in their own language, including Tamil, English, and natural Tanglish.

**What changed (Sarvam AI voice stack).**
- **Short spoken answers (Phase 5):** integrated **Sarvam Dictate** (`POST /v2/dictate`) in `VoiceInput` so readers can speak reverse outlines, analogies, and recall answers, then review and edit the transcript before evaluation by `sarvam-105b`.
- **Listen / read-aloud:** integrated **Bulbul** (`bulbul:v4-flash`, `POST /text-to-speech`) for listening to passages and feedback aloud, with chunked WAV caching and a pace slider (0.5×–2.0×). Listening lives in its own table and never alters silent-reading WPM.
- **Oral reading:** integrated **Saaras v4 batch** (`saaras:v4`, `verbatim`) with word-level Levenshtein alignment (`backend/app/oral_reading.py`) to compute **Oral WPM** separately from silent reading.
- **Real-time voice conversation (v3.0):** integrated the official **Sarvam Voice Agents SDK** (`@sarvam/voice-agents-sdk`, `ConversationAgent` + `BrowserAudioInterface`) in [SamvaadVoiceAssistant.tsx](../frontend/src/components/SamvaadVoiceAssistant.tsx).
  - Security: `SARVAM_API_KEY` stays strictly on FastAPI (`backend/app/ai/sarvam/samvaad_client.py`). The browser passes `apiKey: ""` and fetches a single-use signed WebSocket URL through `/api/sarvam/`.
  - Experience: Tamil-first with Tanglish and English modes, live transcripts with `lang` attributes, listening and speaking level indicators, Mute/Unmute, Stop, Reconnect, HTTPS and mic-permission checks, and structured error handling.

**Result & honesty note.** All voice code paths are wired and covered by offline mock tests; live verification against Sarvam's API and real microphones is still an owner-run step.

---

## Feedback 3 — Girlfriend: "Can we upload documents?"

**Problem.** Readers often want to work with their own PDFs, scans, or photos instead of being limited to Oryva's 33 curated passages.

**What changed (stateless Document AI + Transliterate).**
- Added **Document AI Parse** (`POST /doc-ai/v1/job/parse`) via [doc_ai_client.py](../backend/app/ai/sarvam/doc_ai_client.py) and `POST /api/tools/doc-parse`:
  - Accepts PDF, PNG, JPEG, or TIFF uploads up to 5 MB.
  - Polls the async Sarvam job inside the request (≥5 s interval, 90 s timeout), extracts text blocks in reading order, and normalizes to NFC (`text_metrics.normalize`).
  - Processes files via temporary paths that are deleted in a `finally` block—uploaded documents are never stored permanently.
- Paired it with **Transliterate** (`POST /transliterate`) via [transliterate_client.py](../backend/app/ai/sarvam/transliterate_client.py) and `POST /api/tools/transliterate` so readers can convert up to 1,000 characters of extracted text between Indic scripts and English (including `od-IN` for Odia).
- Passed extracted document text directly into the **Sarvam Voice Agent** via `agent_variables.passage_context` (up to 1,500 chars), linking document upload, script conversion, and live voice conversation on one page: `/tools/scan`.

**Result & honesty note.** This first release is intentionally **stateless** (no DB migration required). It does not yet save uploaded documents into the personal reading library or run comprehension quizzes on them, and live Sarvam Document AI / Transliterate verification is still pending.

---

## Summary of the feedback loop

| Who | Feedback | Solution shipped | Where |
|---|---|---|---|
| Grandma | "It took too long to load." | Advance page loading: Turbopack, middleware redirect, skeletons, `next/dynamic` lazy chunks, `next/font` fallback | `frontend/src/middleware.ts`, `Skeleton.tsx`, lazy reader/AI components |
| Mom | "A voice feature would be good." | Dictate voice answers, Bulbul read-aloud, Saaras v4 oral reading, and official Sarvam Voice Agents (Samvaad) live assistant | `VoiceInput.tsx`, `ListenControl.tsx`, `OralReading.tsx`, `SamvaadVoiceAssistant.tsx` |
| Girlfriend | "Can we upload documents?" | Stateless Document AI parse (PDF/PNG/JPEG/TIFF, max 5 MB) + Transliterate (≤1,000 chars) + voice context handoff | `/tools/scan`, `doc_ai_client.py`, `transliterate_client.py` |

---

## What was added after that (v3.0 hardening & next steps)

After shipping all three feedback items into **`v3.0`**:

1. **Unified single assistant on `/tools/scan`:** consolidated onto the official `@sarvam/voice-agents-sdk` `SamvaadVoiceAssistant` and removed an unused duplicate turn-by-turn draft (`voice_coach.py` / `VoiceCoachPanel.tsx`) so there is only one voice assistant in the codebase.
2. **Server-side credential hygiene:** kept `SARVAM_API_KEY` out of browser code, logs, GitHub Actions, and Docker images; added strict `(org_id, workspace_id, app_id)` allowlist validation on the FastAPI signed-URL proxy.
3. **CI & Docker fix for `@sarvam/voice-agents-sdk@0.0.42`:** caught and fixed a packaging bug where the SDK declared `"node": ">=18.0.0"` in `peerDependencies`, pulling `node@26` into `node_modules/.bin/node` (breaking jsdom `localStorage` in CI and `esbuild` inside `node:22-slim`). Fixed in `.github/workflows/ci.yml` and `frontend/Dockerfile`.
4. **Release hygiene & documentation:** merged feature branches into `master`, removed merged branches/worktrees, tagged and published GitHub Release **`v3.0`**, and synced `README.md`, `architecture.md`, `high-level-design.md`, `low-level-design.md`, `problem.md`, `idea.md`, and `ADR-008`.

### What comes next
- Run live owner verification against Sarvam for Document AI, Transliterate, Bulbul, Mayura, Saaras batch, Prism, and Samvaad (`Conversatio-d666aaff-42b8`).
- Record Lighthouse timings and Playwright screenshots (light & dark, 360px & 1280px).
- Optional next product steps: save parsed documents as personal passages, add RAG/knowledge-base retrieval, Phase 6 (guided pace & controlled comparisons), and Phase 7 (analytics & personalization).
