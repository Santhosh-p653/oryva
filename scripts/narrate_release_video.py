"""Synthesize English and Tamil voiceovers via Sarvam Bulbul TTS (`bulbul:v4-flash`)
and mux them into the 1080p release MP4s with embedded captions.

Reuses `app.ai.sarvam.tts_client.SarvamTTSClient` and reads `SARVAM_API_KEY` through `app.config`.
Never prints the key. Designed to run in GitHub Actions (when `SARVAM_API_KEY` secret is set)
or locally by the owner.

Usage:
  .venv\\Scripts\\python scripts\\narrate_release_video.py --video videos\\output\\oryva-release-v4.mp4 --tag v4 --dry-run
  .venv\\Scripts\\python scripts\\narrate_release_video.py --video videos\\output\\oryva-release-v4.mp4 --tag v4
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ai.sarvam import SarvamTTSClient  # noqa: E402
from app.config import get_settings  # noqa: E402

NARRATIONS: dict[str, tuple[str, str, str, list[tuple[str, str, str]]]] = {
    "en": (
        "en-IN",
        "eng",
        (
            "Meet Oryva — a reading speed and comprehension trainer built for English and ten Indian languages, "
            "powered by Sarvam AI. "
            "Most speed-reading apps reward skimming, but Oryva measures Effective WPM: your real reading speed multiplied by quiz accuracy. "
            "Readers sign in with secure, cookie-based sessions — zero tokens stored in the browser — and step straight into Tamil-first onboarding. "
            "You can tune fonts, text size, and spacing with an instant live preview, designed for fast page loads and comfortable long-form reading. "
            "On the dashboard, Oryva builds a personal three-passage baseline separately for each language, so your progress is always fair and honest. "
            "Switch smoothly across Hindi, English, Tamil, and eight more Indic scripts using grapheme-accurate word counting. "
            "Inside the reading view, pause-aware timers keep measurements clean while Sarvam Bulbul powers natural read-aloud, "
            "Mayura translates single sentences into your support language, Saaras v4 scores oral reading, "
            "and sarvam-105b with Prism and Dictate delivers grounded active-learning feedback. "
            "Next, visit Settings to control typography and support language — any assisted reading is flagged so your baseline stays trustworthy. "
            "Then open the Sarvam AI tools hub: upload PDFs or images with Document AI Parse, convert scripts with Transliterate, "
            "start a live Tamil, Tanglish, or English conversation with the Samvaad Voice Agent, "
            "and dub short videos or audio across twelve Indian languages using Sarvam Content Studio. "
            "Explore the curated public library and try Oryva on GitHub today — open source under Apache 2.0, built end to end with Sarvam AI."
        ),
        [
            ("00:00:00,000", "00:00:09,000", "Meet Oryva — reading speed and comprehension trainer for English and 10 Indian languages, powered by Sarvam AI."),
            ("00:00:09,000", "00:00:18,000", "Effective WPM pairs reading speed with quiz accuracy — secure sessions, zero browser tokens."),
            ("00:00:18,000", "00:00:28,000", "Tamil-first onboarding lets you tune fonts, sizes, and spacing with instant live preview."),
            ("00:00:28,000", "00:00:38,000", "Dashboard builds a personal 3-passage baseline separately for every language."),
            ("00:00:38,000", "00:00:48,000", "Switch across Hindi, English, Tamil, and 8 more Indic languages with script-aware word counts."),
            ("00:00:48,000", "00:01:00,000", "Reading view pairs Bulbul TTS, Mayura Translate, Saaras v4 STT, Dictate, Prism, and sarvam-105b feedback."),
            ("00:01:00,000", "00:01:07,000", "Settings manage typography and support language — assisted readings stay separate from baselines."),
            ("00:01:07,000", "00:01:17,000", "Tools hub: Document AI Parse, Transliterate, Samvaad Voice Agent, and Content Studio Dubbing."),
            ("00:01:17,000", "00:01:24,000", "Open-source under Apache-2.0 — explore the curated library and try Oryva on GitHub."),
        ],
    ),
    "ta": (
        "ta-IN",
        "tam",
        (
            "இது ஒரிவா — ஆங்கிலம் மற்றும் பத்து இந்திய மொழிகளுக்கான வாசிப்பு வேகம் மற்றும் புரிதல் பயிற்சி செயலி, Sarvam AI மூலம் உருவாக்கப்பட்டது. "
            "வேகமாகப் படிப்பது மட்டும் போதாது; புரிந்து படிப்பதே முக்கியம். எனவே ஒரிவா Effective WPM மூலம் உங்கள் உண்மையான வேகத்தையும் வினாடிவினா துல்லியத்தையும் ஒன்றாக அளவிடுகிறது. "
            "பாதுகாப்பான cookie login மூலம் உங்கள் முன்னேற்றம் பாதுகாக்கப்படுகிறது. "
            "தமிழ் முன்னுரிமை onboarding-இல் எழுத்துரு, எழுத்து அளவு, இடைவெளி ஆகியவற்றை நேரடி முன்னோட்டத்துடன் அமைக்கலாம். "
            "Dashboard-இல் ஒவ்வொரு மொழிக்கும் தனித்தனியாக மூன்று பத்திகள் கொண்ட சொந்த baseline உருவாக்கப்படுகிறது. "
            "இந்தி, ஆங்கிலம், தமிழ் உள்ளிட்ட பதினொரு மொழிகளுக்கும் துல்லியமான சொல் எண்ணிக்கையுடன் எளிதாக மாறலாம். "
            "வாசிப்புப் பக்கத்தில் இடைநிறுத்தத்தை உணரும் நேரம் கணக்கிடப்படுகிறது; அதோடு Sarvam Bulbul குரல் வாசிப்பு, Mayura மொழிபெயர்ப்பு, "
            "Saaras v4 வாய்மொழி வாசிப்பு மதிப்பீடு, மற்றும் Dictate, Prism உடன் sarvam-105b பின்னூட்டம் ஆகியவை இணைக்கப்பட்டுள்ளன. "
            "Settings பக்கத்தில் உங்கள் உதவி மொழியைத் தேர்ந்தெடுக்கலாம்; உதவி பெற்ற வாசிப்புகள் உங்கள் baseline-ஐ பாதிக்காது. "
            "AI கருவிகள் பக்கத்தில் Document AI மூலம் ஆவணங்களை ஸ்கேன் செய்யலாம், Transliterate மூலம் எழுத்துமாற்றம் செய்யலாம், "
            "Samvaad Voice Agent உடன் தமிழ், தங்கிலீஷ், ஆங்கிலத்தில் நேரடியாகப் பேசலாம், மேலும் Content Studio Dubbing மூலம் 12 இந்திய மொழிகளில் ஒலிமாற்றம் செய்யலாம். "
            "திறந்த மூல Oryva செயலியை GitHub-இல் இன்று முயற்சி செய்யுங்கள் — Sarvam AI உடன் உருவாக்கப்பட்டது."
        ),
        [
            ("00:00:00,000", "00:00:10,000", "இது ஒரிவா — ஆங்கிலம் மற்றும் 10 இந்திய மொழிகளுக்கான வாசிப்பு பயிற்சி செயலி (Sarvam AI)."),
            ("00:00:10,000", "00:00:20,000", "Effective WPM மூலம் வாசிப்பு வேகத்தையும் புரிதல் துல்லியத்தையும் ஒன்றாக அளவிடலாம்."),
            ("00:00:20,000", "00:00:30,000", "தமிழ் எழுத்துரு, அளவு, இடைவெளியை நேரடி முன்னோட்டத்துடன் அமைக்கலாம்."),
            ("00:00:30,000", "00:00:40,000", "ஒவ்வொரு மொழிக்கும் 3 பத்திகள் கொண்ட சொந்த baseline Dashboard-இல் சேமிக்கப்படும்."),
            ("00:00:40,000", "00:00:50,000", "இந்தி, ஆங்கிலம், தமிழ் உள்ளிட்ட 11 மொழிகளுக்கு எளிதாக மாறலாம்."),
            ("00:00:50,000", "00:01:02,000", "Bulbul TTS, Mayura, Saaras v4, Dictate, Prism மற்றும் sarvam-105b பின்னூட்டம்."),
            ("00:01:02,000", "00:01:10,000", "Settings-இல் உதவி மொழியை அமைக்கலாம்; baseline எப்போதும் நேர்மையாக இருக்கும்."),
            ("00:01:10,000", "00:01:20,000", "Document AI, Transliterate, Samvaad Voice Agent மற்றும் Content Studio Dubbing."),
            ("00:01:20,000", "00:01:26,000", "திறந்த மூல Oryva செயலியை GitHub-இல் முயற்சி செய்யுங்கள்."),
        ],
    ),
}


def format_srt(entries: list[tuple[str, str, str]]) -> str:
    return "\n\n".join(f"{i}\n{start} --> {end}\n{text}" for i, (start, end, text) in enumerate(entries, 1)) + "\n"


def probe_duration(path: Path, run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> float:
    ffprobe = shutil.which("ffprobe") or "ffprobe"
    res = run_cmd(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return max(float(res.stdout.strip() or 0.0), 0.1)


def mux_voiceover(
    *,
    video_in: Path,
    audio_wav: Path,
    srt_file: Path,
    video_out: Path,
    srt_lang: str,
    title: str,
    video_dur: float,
    audio_dur: float,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> None:
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    target_dur = max(video_dur, audio_dur)
    cmd = [ffmpeg, "-y", "-i", str(video_in), "-i", str(audio_wav), "-i", str(srt_file)]
    if audio_dur > video_dur + 0.05:
        extra = audio_dur - video_dur
        cmd += ["-vf", f"tpad=stop_mode=clone:stop_duration={extra:.3f},format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "21"]
    else:
        cmd += ["-c:v", "copy"]
    cmd += [
        "-af", f"apad=whole_dur={target_dur:.3f}",
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-map", "2:s:0",
        "-c:a", "aac",
        "-b:a", "128k",
        "-c:s", "mov_text",
        "-metadata:s:a:0", f"language={srt_lang}",
        "-metadata:s:s:0", f"language={srt_lang}",
        "-metadata", f"title={title}",
        "-movflags", "+faststart",
        "-t", f"{target_dur:.3f}",
        str(video_out),
    ]
    run_cmd(cmd, check=True)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Add Bulbul TTS English and Tamil narration to a release MP4.")
    p.add_argument("--video", required=True, type=Path, help="Silent 1080p input MP4")
    p.add_argument("--tag", required=True, help="Release tag label (e.g. v4)")
    p.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults to video parent)")
    p.add_argument("--languages", default="en,ta", help="Comma-separated languages to narrate (default: en,ta)")
    p.add_argument("--pace", type=float, default=1.05, help="Bulbul speech pace (0.5 to 2.0)")
    p.add_argument("--dry-run", action="store_true", help="Print plan without calling Sarvam or ffmpeg")
    return p


def main(
    argv: list[str] | None = None,
    *,
    tts_client: SarvamTTSClient | None = None,
    run_cmd: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> int:
    args = build_parser().parse_args(argv)
    if not args.video.is_file():
        print(f"Input video not found: {args.video}")
        return 1
    langs = [x.strip() for x in args.languages.split(",") if x.strip()]
    bad = [x for x in langs if x not in NARRATIONS]
    if not langs or bad:
        print(f"Unsupported narration language(s): {', '.join(bad) or '(empty)'}. Choose from: {', '.join(NARRATIONS)}")
        return 1

    out_dir = args.out_dir or args.video.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_tag = "".join(ch if ch.isalnum() or ch in "._-" else "-" for ch in args.tag) or "release"

    print("=== Bulbul TTS Release Video Narration ===")
    print(f"Input video: {args.video}")
    print(f"Languages:   {', '.join(langs)} (pace={args.pace})")
    if args.dry_run:
        for lang in langs:
            bcp47, _, text, _ = NARRATIONS[lang]
            print(f"  [{bcp47}] {len(text)} chars")
        print("Dry run only. No Sarvam or ffmpeg call was made.")
        return 0

    settings = get_settings()
    if tts_client is None and not settings.ai_configured:
        print("SARVAM_API_KEY is not configured; skipping narration.")
        return 0

    client = tts_client or SarvamTTSClient(settings=settings)
    video_dur = probe_duration(args.video, run_cmd=run_cmd)
    print(f"Source video duration: {video_dur:.2f}s")

    for lang in langs:
        bcp47, srt_lang, text, cues = NARRATIONS[lang]
        print(f"\nSynthesizing {bcp47} narration via bulbul:v4-flash ({len(text)} chars)...")
        speech = client.synthesize(text, language=lang, pace=args.pace)
        wav_path = out_dir / f"narration-{safe_tag}.{bcp47}.wav"
        wav_bytes = b"".join(chunk.audio for chunk in speech.chunks)
        wav_path.write_bytes(wav_bytes)

        srt_path = out_dir / f"oryva-release-{safe_tag}.{bcp47}.srt"
        srt_path.write_text(format_srt(cues), encoding="utf-8")

        audio_dur = probe_duration(wav_path, run_cmd=run_cmd)
        print(f"  Audio duration: {audio_dur:.2f}s (speaker={speech.speaker}, est cost=INR {speech.cost_inr:.2f})")

        # English replaces the default release MP4 cleanly via a temp file; Tamil writes *.ta-IN.mp4.
        target_mp4 = out_dir / (
            f"oryva-release-{safe_tag}.mp4" if lang == "en" else f"oryva-release-{safe_tag}.{bcp47}.mp4"
        )
        tmp_mp4 = out_dir / f".tmp-{safe_tag}.{bcp47}.mp4"
        mux_voiceover(
            video_in=args.video,
            audio_wav=wav_path,
            srt_file=srt_path,
            video_out=tmp_mp4,
            srt_lang=srt_lang,
            title=f"Oryva {safe_tag} Release Demo ({bcp47})",
            video_dur=video_dur,
            audio_dur=audio_dur,
            run_cmd=run_cmd,
        )
        tmp_mp4.replace(target_mp4)
        # Clean up intermediate WAV so only MP4 + SRT remain as release assets.
        wav_path.unlink(missing_ok=True)
        print(f"  Wrote voiced MP4: {target_mp4}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
