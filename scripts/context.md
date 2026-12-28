# scripts
Purpose: Helper scripts.
Contents:
- `check_env.py`: prints `SARVAM_API_KEY: configured` or `SARVAM_API_KEY: missing`, never the value.
- `verify_sarvam.py`: the user runs it to check the Sarvam layer with the real key. Makes at most 2 requests, asks first, never prints the key. Tested against mocks, and run once by the owner with a real key (both checks passed).
- `verify_sarvam_languages.py`: the user runs it to probe `sarvam-105b` chat support per language (one request each, asks first, changes no files, prints which registry entries to mark verified). Tested against mocks, and run once by the owner with a real key on 2026-12-26: all 11 languages passed (568 tokens).
- `verify_sarvam.py` product flags: `--open-weight`, `--prism`, `--tts`, `--stt WAV`, `--translate`. Each has its own call and rupee cap and asks first. Tested against mocks; no owner run recorded here yet.
- `verify_sarvam_dictate.py`: the user runs it to check Dictate with one short WAV clip. Tested against mocks.
- `dub_demo_video.py`: owner-run Content Studio / Dubbing script to dub the demo video into English (`en-IN`) and Tamil (`ta-IN`) and export `.srt` subtitles for all 12 supported languages. Asks before sending (or `--yes` for explicit CI opt-in), enforces `--max-inr`, supports `--dry-run`, never prints the key or signed URLs.
- `deploy_lightsail.sh`: deploys Oryva GHCR images to an AWS Lightsail instance using ephemeral SSH credentials from `aws lightsail get-instance-access-details`. Supports `--dry-run`. Never prints AWS keys, `SARVAM_API_KEY`, or SSH keys.
- `generate_release_video.mjs`: encodes raw Playwright `.webm` recordings into 1080p MP4 with soft English `.srt` captions under `videos/output/` and optionally invokes `dub_demo_video.py --yes` for Tamil dubbing (`npm --prefix frontend run video:generate`).
- `narrate_release_video.py`: synthesizes English (`en-IN`) and Tamil (`ta-IN`) voiceovers via Bulbul TTS (`bulbul:v4-flash`) and muxes them with embedded `.srt` captions into `oryva-release-<tag>.mp4` and `oryva-release-<tag>.ta-IN.mp4`.
- `demo_server.py`: starts the backend for recording the demo video: fresh SQLite database, migrations, at most 10 Sarvam calls, no retries, stops after any 402 or 429, logs only status and token counts. See [`docs/demo/context.md`](../docs/demo/context.md).
Depends on: `backend/app/config.py`, `backend/app/ai/sarvam/`, `backend/app/languages/`.
Used by: the user.
Rules: No network calls, except the verify scripts and `demo_server.py` when the user runs them (`AGENTS.md` rule 6). Agents never run the verify scripts.
Status: Verify scripts for chat and languages run by the owner; product and Dictate checks not yet.
Last updated: 2026-12-27.
