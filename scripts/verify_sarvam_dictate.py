"""Checks Dictate with your real key and one short WAV clip. YOU run this; agents never do.

It sends exactly one request to `POST /v2/dictate` through the app's SarvamDictateClient (style "none",
language from --language), and prints the transcript, the finished text, `degraded` and the cost.
Caps: 1 request, clip of 30 seconds or less, at most INR 0.25. The key and the audio are never printed.

Usage (from the repo root, with the venv active):
    python scripts/verify_sarvam_dictate.py clip.wav --language ta
    python scripts/verify_sarvam_dictate.py clip.wav --language en --yes

Exit codes: 0 passed, 1 failed, 2 key missing, bad file or you declined.
"""

from __future__ import annotations

import argparse
import sys
import wave
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ai.sarvam import RetryPolicy, SarvamDictateClient, SarvamError  # noqa: E402
from app.ai.sarvam.dictate_client import MAX_CLIP_SECONDS, PRICE_PER_MINUTE_INR  # noqa: E402
from app.config import ENV_VAR_NAME, Settings, get_settings  # noqa: E402
from app.languages.dictate import DICTATE_CODES  # noqa: E402

MAX_CALLS = 1
MAX_INR = 0.25


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    client: SarvamDictateClient | None = None,
    out: Callable[[str], None] = print,
) -> int:
    parser = argparse.ArgumentParser(description="One real Dictate request with your WAV clip.")
    parser.add_argument("wav", type=Path)
    parser.add_argument("--language", default="en", choices=sorted(DICTATE_CODES))
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)

    settings = settings or get_settings()
    out(f"{ENV_VAR_NAME}: {'configured' if settings.ai_configured else 'missing'}")
    if not settings.ai_configured:
        return 2
    if not args.wav.is_file():
        out(f"File not found: {args.wav}")
        return 2
    try:
        with wave.open(str(args.wav), "rb") as w:
            seconds = w.getnframes() / float(w.getframerate())
    except (wave.Error, EOFError):
        out("The file is not a readable WAV.")
        return 2
    if seconds > MAX_CLIP_SECONDS:
        out(f"The clip is {seconds:.1f} s; Dictate clips must be {MAX_CLIP_SECONDS} s or less.")
        return 2
    estimate = seconds / 60 * PRICE_PER_MINUTE_INR
    if estimate > MAX_INR:
        out(f"Estimated cost INR {estimate:.3f} is over the cap of INR {MAX_INR}.")
        return 2
    if not args.yes:
        out(f"This sends {MAX_CALLS} real request to Dictate ({seconds:.1f} s, about INR {estimate:.3f}).")
        if input("Type yes to continue: ").strip().lower() != "yes":
            out("Cancelled. Nothing was sent.")
            return 2

    client = client or SarvamDictateClient(settings=settings, retry=RetryPolicy(max_attempts=1))
    code = DICTATE_CODES[args.language]
    try:
        result = client.transcribe(args.wav.read_bytes(), content_type="audio/wav", language_code=code)
    except SarvamError as err:
        out(f"[FAIL] dictate: {type(err).__name__} status={err.status_code} code={err.error_code} "
            f"request_id={err.request_id}")
        return 1
    out(f"[PASS] dictate {code}: model={result.model} audio={result.audio_seconds:.1f}s "
        f"degraded={result.degraded} cost=INR {result.cost_inr:.4f} request_id={result.request_id}")
    out(f"       transcript: {' '.join(result.transcript.split())[:160]}")
    out(f"       text:       {' '.join(result.text.split())[:160]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
