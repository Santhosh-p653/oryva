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
            "Meet Oryva, an open-source reading speed and comprehension trainer for English and ten Indian languages. "
            "Customize Tamil-first fonts and sizes with fast page loading. "
            "Track Effective WPM against your own three-passage baseline per language. "
            "Switch between Hindi, English, and Tamil passages, then scan documents, transliterate scripts, "
            "and talk with the Sarvam Voice Agent. Try Oryva on GitHub."
        ),
        [
            ("00:00:00,000", "00:00:06,000", "Meet Oryva — open-source reading speed and comprehension trainer for 11 languages."),
            ("00:00:06,000", "00:00:11,000", "Customize Tamil-first fonts and sizes with fast page loading."),
            ("00:00:11,000", "00:00:17,000", "Track Effective WPM against your own 3-passage baseline per language."),
            ("00:00:17,000", "00:00:26,000", "Scan documents, transliterate scripts, and talk with the Sarvam Voice Agent."),
        ],
    ),
    "ta": (
        "ta-IN",
        "tam",
        (
            "இது ஒரிவா. ஆங்கிலம் மற்றும் பத்து இந்திய மொழிகளுக்கான திறந்த மூல வாசிப்பு வேகம் மற்றும் புரிதல் பயிற்சி செயலி. "
            "தமிழ் எழுத்துரு, அளவு மற்றும் வேகமான பக்கங்களை அமைக்கலாம். "
            "Effective WPM மூலம் ஒவ்வொரு மொழிக்கும் உங்கள் சொந்த baseline உடன் ஒப்பிடலாம். "
            "ஆவணங்களை ஸ்கேன் செய்யவும், எழுத்துமாற்றம் செய்யவும், Sarvam குரல் உதவியாளருடன் பேசவும் முடியும்."
        ),
        [
            ("00:00:00,000", "00:00:06,500", "இது ஒரிவா — 11 மொழிகளுக்கான வாசிப்பு வேகம் மற்றும் புரிதல் பயிற்சி செயலி."),
            ("00:00:06,500", "00:00:12,000", "தமிழ் எழுத்துரு, அளவு மற்றும் வேகமான பக்கங்களை அமைக்கலாம்."),
            ("00:00:12,000", "00:00:18,000", "Effective WPM மூலம் உங்கள் சொந்த baseline உடன் ஒப்பிடலாம்."),
            ("00:00:18,000", "00:00:26,000", "ஆவணங்களை ஸ்கேன் செய்து, எழுத்துமாற்றம் செய்து, Sarvam குரல் உதவியாளருடன் பேசலாம்."),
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
