# Release Video Pipeline

Oryva includes an automated, deterministic **1080p MP4** release-video pipeline that records genuine Playwright browser interactions (no mock slideshows, no real user data, no API keys on screen), adds English soft captions (`.srt`), optionally dubs into **Tamil** via Sarvam’s official **Dubbing API**, uploads artifacts, and attaches assets to the matching GitHub Release.

## Files
- [frontend/playwright.release.config.ts](../frontend/playwright.release.config.ts) — 1920×1080 Playwright config (Chromium in CI, installed Edge locally).
- [frontend/e2e/release.spec.ts](../frontend/e2e/release.spec.ts) — deterministic walkthrough (home → register fake user → Tamil onboarding → dashboard → HI/EN/TA picker → Tamil paragraph reading → `/tools/scan` Document AI, Transliterate & Samvaad UI → library).
- [scripts/generate_release_video.mjs](../scripts/generate_release_video.mjs) — encodes `videos/output/oryva-release-<tag>.mp4` (`libx264`, `yuv420p`, `+faststart`, embedded English `.srt`), and optionally triggers Tamil dubbing.
- [scripts/narrate_release_video.py](../scripts/narrate_release_video.py) — synthesizes **English (`en-IN`) and Tamil (`ta-IN`) Bulbul TTS (`bulbul:v4-flash`) voiceovers**, muxes AAC audio + embedded captions, and outputs `oryva-release-<tag>.mp4` and `oryva-release-<tag>.ta-IN.mp4` (verified live on **`v4`**, run `52148212961`).
- [scripts/dub_demo_video.py](../scripts/dub_demo_video.py) — official `sarvamai` Dubbing API wrapper for voice-cloned dubbing of recorded narration (supports `--dry-run`, `--max-inr`, interactive confirmation, `--yes` for CI, EN/TA dubbing, and all 12 SRT subtitle languages).
- [.github/workflows/release-video.yml](../.github/workflows/release-video.yml) — tag-triggered GitHub Actions workflow with concurrency protection, Bulbul EN+TA narration, artifact upload, and Release asset attachment.

## Next planned video improvements
- Implemented (2026-12-28): extended `release.spec.ts`, `generate_release_video.mjs`, and `narrate_release_video.py` to an **~80-second** walkthrough covering Home, Login, Register, Onboarding, Dashboard, Language Switch, Reading Page, Settings, `/tools/scan` (Document AI, Transliterate, Samvaad Voice Agent, Content Studio Dubbing), and Library with polished English + Tamil Sarvam-focused narration.
- Pending: switch the **English** narration voice to a male `bulbul:v4-flash` persona on the next tag.
- Pending: add narration scripts and `.srt` cues for additional Indian languages (`--languages` already supports Oryva's 11-language `SPEAKERS` map).

## Local execution
Prerequisites: running backend (`scripts/demo_server.py` or `uvicorn`), running frontend (`npm run build && npm run start`), and `ffmpeg` on `PATH`.

```bash
# Dry run (validates arguments & paths only, zero network/browser calls)
npm --prefix frontend run video:generate -- --tag v1.0.0 --dry-run

# Record genuine 1080p interactions & encode MP4 + SRT into videos/output/
npm --prefix frontend run video:generate -- --tag v1.0.0 --record

# Optional: also dub into Tamil via Sarvam Dubbing API (requires local SARVAM_API_KEY)
npm --prefix frontend run video:generate -- --tag v1.0.0 --dub-tamil --minutes 1.0
```

Outputs land in `videos/output/` (git-ignored):
- `oryva-release-<tag>.mp4` (1080p H.264 with soft English subtitle track)
- `oryva-release-<tag>.en-IN.srt`
- `oryva-demo.ta-IN.mp4` and `oryva-demo.ta-IN.srt` (when Tamil dubbing runs)

## GitHub Secrets & Variables
Existing `ci.yml` and `docker.yml` require **no** Sarvam secrets.

For the **optional** Tamil dubbing stage in `release-video.yml`:
- **Secret `SARVAM_API_KEY`** *(optional)* — your Sarvam API key, used only in the optional dubbing step via `env:`. If absent, the workflow logs a notice and skips dubbing cleanly.
- **Repository Variable `ORYVA_ENABLE_TAMIL_DUB`** *(optional)* — set to `true` under *Settings → Secrets and variables → Actions → Variables* to run Tamil dubbing automatically on `v*` tag pushes. (Otherwise, dubbing runs only when triggered via `workflow_dispatch` with `dub_tamil: true`.)

> **Honesty note:** The live Sarvam Dubbing API stage has not been run against real credentials in this repository. All client/script logic is tested offline against fakes in `backend/tests/test_dubbing.py`.

## Triggering a release
```bash
git tag v1.0.0 && git push origin v1.0.0
```
That triggers `.github/workflows/release-video.yml` (and `.github/workflows/docker.yml`), uploads `oryva-release-video-<tag>` artifacts, and attaches all generated `.mp4` and `.srt` files to the `v1.0.0` GitHub Release.
