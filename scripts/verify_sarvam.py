"""Checks that the Sarvam layer works with your real key. YOU run this; agents never do.

It makes at most MAX_CALLS real requests (this uses a small amount of credit):
  1. an English reply
  2. a Tamil reply, checked for Tamil script

Budget caps: MAX_CALLS requests, MAX_TOKENS_PER_CALL output tokens each, MAX_TOTAL_TOKENS overall.
Retries are off, so one check is one request. The key is never printed.

Usage (from the repo root, with the venv active):
    python scripts/verify_sarvam.py          asks before sending anything
    python scripts/verify_sarvam.py --yes    skips the question

Exit codes: 0 all checks passed, 1 a check failed, 2 key missing or you declined.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ai.sarvam import (  # noqa: E402
    RetryPolicy,
    SarvamChatClient,
    SarvamError,
    SarvamResponseError,
)
from app.ai.sarvam.usage import SARVAM_105B_PRICING  # noqa: E402
from app.config import ENV_VAR_NAME, Settings, get_settings  # noqa: E402

MAX_CALLS = 2
MAX_TOKENS_PER_CALL = 1000  # reasoning tokens count against this. 300 was too low: reasoning used 299 of them
MAX_TOTAL_TOKENS = 3000  # prompt plus completion, across all calls

TAMIL_RANGE = (0x0B80, 0x0BFF)

CHECKS = (
    ("English reply", "Reply with one short greeting in English. Use at most ten words.", None),
    ("Tamil reply", "Reply with one short greeting in Tamil. Use at most ten words.", "tamil"),
)


def has_tamil(text: str) -> bool:
    return any(TAMIL_RANGE[0] <= ord(ch) <= TAMIL_RANGE[1] for ch in text)


def run_checks(client: SarvamChatClient, out: Callable[[str], None] = print) -> int:
    failures = 0
    calls = 0
    for name, prompt, expect in CHECKS:
        if calls >= MAX_CALLS or client.usage_log.total_tokens >= MAX_TOTAL_TOKENS:
            out(f"[SKIP] {name}: budget reached")
            failures += 1
            continue
        calls += 1
        try:
            result = client.complete(
                [{"role": "user", "content": prompt}],
                max_tokens=MAX_TOKENS_PER_CALL,
                reasoning_effort="low",
            )
        except SarvamError as err:
            failures += 1
            out(
                f"[FAIL] {name}: {type(err).__name__} status={err.status_code} "
                f"code={err.error_code} request_id={err.request_id}"
            )
            if isinstance(err, SarvamResponseError):
                out(f"       {err}")  # holds only finish reason and token counts
                if "max_tokens_hit=True" in str(err):
                    out("       The reply ran out of tokens. Raise MAX_TOKENS_PER_CALL in this script.")
            continue

        if expect == "tamil" and not has_tamil(result.text):
            failures += 1
            out(f"[FAIL] {name}: the reply has no Tamil script")
            continue

        usage = result.usage
        preview = " ".join(result.text.split())[:120]
        out(
            f"[PASS] {name}: model={result.model} tokens={usage.total_tokens} "
            f"latency={usage.latency_seconds:.1f}s finish={result.finish_reason}"
        )
        out(f"       reply: {preview}")

    cost = client.usage_log.total_cost
    cost_text = (
        f"Cost: about INR {cost:.4f} (list price, see ADR-001)." if cost is not None else "Cost: unknown (no pricing configured)."
    )
    out(f"Requests: {calls} of {MAX_CALLS} allowed. Tokens used: {client.usage_log.total_tokens}. {cost_text}")
    out("All checks passed." if failures == 0 else f"{failures} check(s) failed.")
    return 0 if failures == 0 else 1


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    client: SarvamChatClient | None = None,
    out: Callable[[str], None] = print,
) -> int:
    parser = argparse.ArgumentParser(description="Check the Sarvam integration with your real key.")
    parser.add_argument("--yes", action="store_true", help="do not ask before sending requests")
    args = parser.parse_args(argv)

    settings = settings or get_settings()
    out(f"{ENV_VAR_NAME}: {'configured' if settings.ai_configured else 'missing'}")
    if not settings.ai_configured:
        out("Set the key in the root .env file or the environment, then run this again.")
        return 2

    if not args.yes:
        out(
            f"This sends up to {MAX_CALLS} real requests to Sarvam "
            f"(at most {MAX_TOKENS_PER_CALL} output tokens each) and uses credit."
        )
        if input("Type yes to continue: ").strip().lower() != "yes":
            out("Cancelled. Nothing was sent.")
            return 2

    client = client or SarvamChatClient(
        settings=settings, retry=RetryPolicy(max_attempts=1), pricing=SARVAM_105B_PRICING
    )
    return run_checks(client, out)


if __name__ == "__main__":
    raise SystemExit(main())
