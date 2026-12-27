"""Owner-run script to dub the Oryva demo video into English & Tamil and export SRT subtitles
for all 12 Sarvam Content Studio / Dubbing languages.

NEVER run by AI agents. Always prints the cost estimate and asks for confirmation before sending.
Never prints SARVAM_API_KEY or signed upload/download URLs.

Usage (from repo root):
  # Preview plan and cost only (no network calls):
  .venv\\Scripts\\python scripts\\dub_demo_video.py --input docs\\demo\\oryva-demo.mp4 --minutes 1.5 --dry-run

  # Dub video + SRT into English & Tamil, and export SRT subtitles for all 12 languages:
  .venv\\Scripts\\python scripts\\dub_demo_video.py --input docs\\demo\\oryva-demo.mp4 --minutes 1.5 --all-subtitles
"""

from __future__ import annotations

import argparse
import mimetypes
import sys
from collections.abc import Callable
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ai.sarvam import (  # noqa: E402
    DUBBING_TARGET_CODES,
    DubbingExport,
    SarvamDubbingClient,
)
from app.ai.sarvam.dubbing_client import DEFAULT_DUB_TARGETS  # noqa: E402
from app.ai.sarvam.usage import DUBBING_INR_PER_MINUTE  # noqa: E402
from app.config import get_settings  # noqa: E402

DEFAULT_VIDEO_DIR = ROOT / "docs" / "demo" / "output" / "dubbed"
DEFAULT_SUBTITLES_DIR = ROOT / "docs" / "demo" / "subtitles"


def _parse_langs(raw: str) -> list[str]:
    langs = [item.strip() for item in raw.split(",") if item.strip()]
    bad = [c for c in langs if c not in DUBBING_TARGET_CODES]
    if not langs or bad:
        raise ValueError(
            f"Invalid language code(s): {', '.join(bad) or '(empty)'}. "
            f"Supported (12): {', '.join(DUBBING_TARGET_CODES)} (note: Odia is or-IN)."
        )
    return list(dict.fromkeys(langs))


def estimate_cost_inr(minutes: float, dub_langs: list[str], extra_sub_langs: list[str]) -> float:
    """Worst-case Pay-as-you-go estimate before any free Content Studio dubbing allowance."""
    total_lang_minutes = minutes * (len(dub_langs) + len(extra_sub_langs))
    return round(total_lang_minutes * DUBBING_INR_PER_MINUTE, 2)


def _download(url: str, dest: Path, http_get: Callable[..., httpx.Response] = httpx.get) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    resp = http_get(url, timeout=180.0, follow_redirects=True)
    resp.raise_for_status()
    dest.write_bytes(resp.content)


def _save_exports(
    exports: list[DubbingExport],
    *,
    video_dir: Path,
    subtitles_dir: Path,
    http_get: Callable[..., httpx.Response] = httpx.get,
) -> list[Path]:
    saved: list[Path] = []
    for item in exports:
        if item.status != "completed" or not item.download_url:
            continue
        lang = item.target_language
        if item.export_type == "srt":
            dest = subtitles_dir / f"oryva-demo.{lang}.srt"
        elif item.export_type == "video":
            dest = video_dir / f"oryva-demo.{lang}.mp4"
        elif item.export_type in ("audio", "mp3"):
            dest = video_dir / f"oryva-demo.{lang}.{item.export_type}"
        else:
            continue
        _download(item.download_url, dest, http_get=http_get)
        saved.append(dest)
    return saved


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Dub the Oryva demo video via Sarvam Content Studio / Dubbing API.")
    p.add_argument("--input", required=True, type=Path, help="Path to source video (.mp4 or .webm)")
    p.add_argument("--source-lang", default="en-IN", help="Source language code (default: en-IN)")
    p.add_argument("--dub-langs", default=",".join(DEFAULT_DUB_TARGETS), help="Comma-separated video+SRT dub targets")
    p.add_argument(
        "--all-subtitles",
        action="store_true",
        help="Also run an SRT-only export job for the remaining 10 supported Sarvam Dubbing languages",
    )
    p.add_argument("--minutes", required=True, type=float, help="Source video duration in minutes (for cost cap)")
    p.add_argument("--max-inr", type=float, default=1200.0, help="Hard rupee cap for worst-case estimate")
    p.add_argument("--no-voice-cloning", action="store_true", help="Disable zero-shot voice cloning")
    p.add_argument("--video-dir", type=Path, default=DEFAULT_VIDEO_DIR)
    p.add_argument("--subtitles-dir", type=Path, default=DEFAULT_SUBTITLES_DIR)
    p.add_argument("--dry-run", action="store_true", help="Print plan and cost estimate without calling Sarvam")
    p.add_argument(
        "--yes",
        action="store_true",
        help="Skip interactive prompt (for explicit CI/automated runs where SARVAM_API_KEY is provided via secrets)",
    )
    return p


def main(
    argv: list[str] | None = None,
    *,
    client: SarvamDubbingClient | None = None,
    input_fn: Callable[[str], str] = input,
    http_get: Callable[..., httpx.Response] = httpx.get,
) -> int:
    args = build_parser().parse_args(argv)
    if not args.input.is_file():
        print(f"Input file not found: {args.input}")
        return 1
    if args.minutes <= 0:
        print("--minutes must be positive.")
        return 1

    dub_langs = _parse_langs(args.dub_langs)
    extra_sub_langs = [c for c in DUBBING_TARGET_CODES if c not in dub_langs] if args.all_subtitles else []
    est = estimate_cost_inr(args.minutes, dub_langs, extra_sub_langs)

    print("=== Sarvam Content Studio / Dubbing plan ===")
    print(f"Input video:          {args.input} ({args.minutes:.2f} min, source={args.source_lang})")
    print(f"Job 1 (video + srt):  {', '.join(dub_langs)} (voice_cloning={not args.no_voice_cloning})")
    if extra_sub_langs:
        print(f"Job 2 (srt only):     {', '.join(extra_sub_langs)} ({len(extra_sub_langs)} languages)")
    print(f"Output videos:        {args.video_dir}")
    print(f"Output subtitles:     {args.subtitles_dir}")
    print(f"Worst-case estimate:  INR {est:.2f} (at INR {DUBBING_INR_PER_MINUTE:.2f}/min/lang before free allowance)")
    print(f"Hard cap (--max-inr): INR {args.max_inr:.2f}")

    if args.dry_run:
        print("Dry run only. No Sarvam call was made.")
        return 0

    if est > args.max_inr:
        print(f"Refusing to proceed: estimate INR {est:.2f} exceeds --max-inr INR {args.max_inr:.2f}.")
        return 2

    settings = get_settings()
    if client is None and not settings.ai_configured:
        print("SARVAM_API_KEY is missing. Set it in root .env or the environment.")
        return 1

    if not args.yes:
        answer = input_fn("Send upload(s) to Sarvam Dubbing API now? [y/N]: ").strip().lower()
        if answer not in ("y", "yes"):
            print("Cancelled. No Sarvam call was made.")
            return 0

    dub_client = client or SarvamDubbingClient(settings=settings)
    ctype = mimetypes.guess_type(str(args.input))[0] or "video/mp4"

    def progress(label: str) -> Callable[[str, int], None]:
        def _cb(state: str, pct: int) -> None:
            print(f"  [{label}] status={state} progress={pct}%")

        return _cb

    print("\nStarting Job 1 (video + srt)...")
    job1_id, exports1 = dub_client.dub_file(
        args.input,
        source_language_code=args.source_lang,
        target_language_codes=dub_langs,
        export_options=("video", "srt"),
        content_type=ctype,
        voice_cloning=not args.no_voice_cloning,
        estimated_minutes=args.minutes,
        job_name="oryva-demo-v3-en-ta",
        on_progress=progress("video+srt"),
    )
    print(f"Job 1 completed: {job1_id}")
    saved = _save_exports(exports1, video_dir=args.video_dir, subtitles_dir=args.subtitles_dir, http_get=http_get)

    if extra_sub_langs:
        print("\nStarting Job 2 (srt only for remaining languages)...")
        job2_id, exports2 = dub_client.dub_file(
            args.input,
            source_language_code=args.source_lang,
            target_language_codes=extra_sub_langs,
            export_options=("srt",),
            content_type=ctype,
            voice_cloning=False,
            estimated_minutes=args.minutes,
            job_name="oryva-demo-v3-subtitles",
            on_progress=progress("srt-only"),
        )
        print(f"Job 2 completed: {job2_id}")
        saved += _save_exports(exports2, video_dir=args.video_dir, subtitles_dir=args.subtitles_dir, http_get=http_get)

    print(f"\nSaved {len(saved)} file(s):")
    for p in saved:
        print(f"  - {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
