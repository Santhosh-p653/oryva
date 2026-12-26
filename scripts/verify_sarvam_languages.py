"""Probes which languages sarvam-105b really answers in on /v2/chat/completions. YOU run this; agents never do.

Sarvam's docs say the model covers "10 Indian languages + English" but do not name them, and chat
support is not implied by the translation or speech language lists. This sends one small request per
language and checks that the reply is in the expected script. It changes no files. For each language
that passes, it tells you which registry entry to mark VERIFIED in backend/app/languages/registry.py.

Limits: MAX_CALLS requests (one per language), MAX_TOKENS_PER_CALL output tokens each,
MAX_TOTAL_TOKENS overall. Retries are off. The key is never printed. A pass is a greeting-level
check of script only; it does not judge grammar or question quality.

Usage (from the repo root, with the venv active):
    python scripts/verify_sarvam_languages.py                  asks first, probes all languages
    python scripts/verify_sarvam_languages.py --language hi    probe one (repeat the flag for more)
    python scripts/verify_sarvam_languages.py --yes            skips the question

Exit codes: 0 all probed languages passed, 1 a probe failed, 2 key missing or you declined.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ai.sarvam import RetryPolicy, SarvamChatClient, SarvamError  # noqa: E402
from app.ai.sarvam.usage import SARVAM_105B_PRICING  # noqa: E402
from app.config import ENV_VAR_NAME, Settings, get_settings  # noqa: E402
from app.languages import CHAT_ENDPOINT, CHAT_MODEL, REGISTRY, LanguageSpec, script_ratio  # noqa: E402

MAX_CALLS = 11
MAX_TOKENS_PER_CALL = 600  # reasoning is off, so this is ample for one short sentence
MAX_TOTAL_TOKENS = 8000  # prompt plus completion, across all calls


def probe_prompt(spec: LanguageSpec) -> str:
    return (
        f"Write one short sentence about the sea in {spec.name} ({spec.native_name}). "
        f"Use {spec.validation.script_name} script only. Use at most fifteen words."
    )


def run_probes(client: SarvamChatClient, specs: list[LanguageSpec], out: Callable[[str], None] = print) -> int:
    failures = 0
    calls = 0
    passed: list[LanguageSpec] = []
    for spec in specs:
        if calls >= MAX_CALLS or client.usage_log.total_tokens >= MAX_TOTAL_TOKENS:
            out(f"[SKIP] {spec.name} ({spec.code}): budget reached")
            failures += 1
            continue
        calls += 1
        try:
            result = client.complete(
                [{"role": "user", "content": probe_prompt(spec)}],
                max_tokens=MAX_TOKENS_PER_CALL,
                reasoning_effort="none",
            )
        except SarvamError as err:
            failures += 1
            out(
                f"[FAIL] {spec.name} ({spec.code}): {type(err).__name__} status={err.status_code} "
                f"code={err.error_code} request_id={err.request_id}"
            )
            continue

        ratio = script_ratio(result.text, spec)
        minimum = spec.validation.min_script_ratio
        if ratio is None or ratio < minimum:
            failures += 1
            shown = "no letters" if ratio is None else f"{ratio:.0%} {spec.validation.script_name}"
            out(f"[FAIL] {spec.name} ({spec.code}): reply is {shown}, need {minimum:.0%}")
            continue
        passed.append(spec)
        out(
            f"[PASS] {spec.name} ({spec.code}): {ratio:.0%} {spec.validation.script_name}, "
            f"tokens={result.usage.total_tokens}"
        )

    cost = client.usage_log.total_cost
    cost_text = f"about INR {cost:.4f} (list price)" if cost is not None else "unknown"
    out(f"Requests: {calls} of {MAX_CALLS} allowed. Tokens used: {client.usage_log.total_tokens}. Cost: {cost_text}.")
    if passed:
        out(f"Passed on {CHAT_MODEL} {CHAT_ENDPOINT}. In backend/app/languages/registry.py, set sarvam_support to")
        out("SarvamSupport.VERIFIED and verified_on to today's date for: " + ", ".join(s.code for s in passed))
    out("All probes passed." if failures == 0 else f"{failures} probe(s) failed or were skipped.")
    return 0 if failures == 0 else 1


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    client: SarvamChatClient | None = None,
    out: Callable[[str], None] = print,
) -> int:
    parser = argparse.ArgumentParser(description="Probe Sarvam chat support per language with your real key.")
    parser.add_argument("--yes", action="store_true", help="do not ask before sending requests")
    parser.add_argument("--language", action="append", metavar="CODE", help="registry code, e.g. hi (repeatable)")
    args = parser.parse_args(argv)

    if args.language:
        specs = [REGISTRY.get(c) for c in args.language]
        unknown = [c for c, s in zip(args.language, specs) if s is None]
        if unknown:
            out(f"Unknown language code(s): {', '.join(unknown)}. Known: {', '.join(s.code for s in REGISTRY.all())}")
            return 2
    else:
        specs = REGISTRY.all()
    specs = [s for s in specs if s is not None]

    settings = settings or get_settings()
    out(f"{ENV_VAR_NAME}: {'configured' if settings.ai_configured else 'missing'}")
    if not settings.ai_configured:
        out("Set the key in the root .env file or the environment, then run this again.")
        return 2

    if not args.yes:
        out(
            f"This sends up to {min(len(specs), MAX_CALLS)} real requests to Sarvam ({CHAT_MODEL}, "
            f"at most {MAX_TOKENS_PER_CALL} output tokens each) and uses credit."
        )
        if input("Type yes to continue: ").strip().lower() != "yes":
            out("Cancelled. Nothing was sent.")
            return 2

    client = client or SarvamChatClient(
        settings=settings, retry=RetryPolicy(max_attempts=1), pricing=SARVAM_105B_PRICING
    )
    return run_probes(client, specs, out)


if __name__ == "__main__":
    raise SystemExit(main())
