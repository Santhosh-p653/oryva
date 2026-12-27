# docs/demo
Purpose: The demo video linked from the README, and how to record it again.
Contents:
- `oryva-demo.webm`: 20-second demo, 1280×720, no audio. Fake user. Register, onboarding (Tamil, serif, larger text), dashboard with a baseline row for all 11 languages, passage picker switching Hindi, English and Tamil, a Tamil passage page. Page loading trimmed; plays at about 1.8× speed. No AI step.
- `v3-recording-script.md`: shot-by-shot `v3.0` recording script (~90 s), English narration, Tamil reference narration, all-12 subtitle checklist, and tomorrow's step-by-step commands.
- `subtitles/`: planned destination for exported `.srt` subtitle files in all 12 Sarvam Dubbing languages (see its `context.md`).
- `output/`: raw Playwright recordings, dubbed videos, and the trimmed copy. Ignored by git; not committed.
Recorded: 2026-12-26 with `frontend/e2e/short.spec.ts`, Microsoft Edge 159.0.4402.78 (Playwright channel `msedge`), `@playwright/test` 1.66.1. That run made no Sarvam calls. One earlier failed full-flow run made 1 call (489 prompt and 4000 completion tokens).

## Re-record (Windows, cmd)
Drive C: was low on space, so Playwright's files go to E:.
```
mkdir E:\pw-browsers E:\tmp
set PLAYWRIGHT_BROWSERS_PATH=E:\pw-browsers
set TEMP=E:\tmp
set TMP=E:\tmp
cd frontend
npm install
npx playwright install ffmpeg
```
Do not run `npx playwright install chromium`; the config uses the installed Edge (`channel: "msedge"`).

Backend, in its own terminal (fresh SQLite database in `E:\tmp\oryva-demo`, migrations applied, at most 10 Sarvam calls, no retries, stops after any 402 or 429, logs only status and token counts to `E:\tmp\oryva-demo\sarvam_calls.jsonl`):
```
.venv\Scripts\python scripts\demo_server.py
```
Frontend, in its own terminal. Use a production build: `next dev` compiled pages too slowly and dropped proxied requests.
```
cd frontend
set ORYVA_BACKEND_URL=http://127.0.0.1:8000
npx next build
npx next start -p 3000
```
Record (video lands in `docs/demo/output/<test>/video.webm`):
```
cd frontend
set PLAYWRIGHT_BROWSERS_PATH=E:\pw-browsers
npx playwright test e2e/short.spec.ts
```
`e2e/demo.spec.ts` is the full flow with a live AI step; it makes Sarvam calls through your key in `.env` and has not passed yet.

Trim: the raw clip starts with about 89 s of loading. Playwright's ffmpeg has only `trim`/`scale` filters and the VP9 encoder:
```
E:\pw-browsers\ffmpeg-1013\ffmpeg-win64.exe -ss 89.3 -i <raw>.webm -an -c:v libvpx-vp9 -b:v 1.5M cut.webm
E:\pw-browsers\ffmpeg-1013\ffmpeg-win64.exe -itsscale 0.55 -i cut.webm -an -c:v libvpx-vp9 -b:v 1.5M docs\demo\oryva-demo.webm
```
Check the new start time against the new raw clip first; 89.3 s fits only the 2026-12-26 recording.

Depends on: `frontend/playwright.config.ts`, `frontend/e2e/`, `scripts/demo_server.py`.
Used by: `README.md` (Demo section).
Rules: Only the final trimmed video is committed (owner's decision, 2026-12-26). Fake data only; no terminal, DevTools, settings with the key, or `.env` on screen.
Status: Done for the short clip. Full flow with AI: not yet.
Last updated: 2026-12-27.
