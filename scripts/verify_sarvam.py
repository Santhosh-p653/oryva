"""Checks that the Sarvam layer works with your real key. YOU run this; agents never do.

It makes at most MAX_CALLS real requests (this uses a small amount of credit):
  1. an English reply
  2. a Tamil reply, checked for Tamil script

Budget caps: MAX_CALLS requests, MAX_TOKENS_PER_CALL output tokens each, MAX_TOTAL_TOKENS overall.
Retries are off, so one check is one request. The key is never printed.

Usage (from the repo root, with the venv active):
    python scripts/verify_sarvam.py          asks before sending anything
    python scripts/verify_sarvam.py --yes    skips the question

Product checks (ADR-008). Each has its own call cap and rupee cap (PRODUCT_CAPS) and asks first:
    --open-weight [--models a,b] [--languages en,ta] [--write-candidates run.json]
                          GET /v2/models, then question drafts per model and language, with Prism checks
    --prism               one Sarvam Prism decision
    --tts [--languages en,ta] [--out-dir DIR]   one Bulbul v4 Flash sample per language, saved as WAV
    --stt WAV [--stt-language ta]              one Saaras v4 batch job (verbatim) for your WAV file
    --translate           two short Mayura translations (en->ta, en->or)

Exit codes: 0 all checks passed, 1 a check failed, 2 key missing or you declined.
"""

from __future__ import annotations

import argparse
import json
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


# --- product checks (ADR-008). Each has its own call cap and spending cap, in rupees -------------------

PRODUCT_CAPS = {
    # flag: (max calls, max INR)
    "open_weight": (8, 3.00),  # model list + up to 2 models x 2 languages (chat), plus their Prism checks
    "prism": (1, 0.05),
    "tts": (2, 0.50),
    "stt": (1, 1.50),  # one batch job; a 2-minute WAV costs about INR 1
    "translate": (2, 0.10),
}
OPEN_WEIGHT_PASSAGES = {"en": "en-aesop-lion-and-mouse", "ta": "ta-ponniyin-selvan-1-1-a"}


class CapReached(Exception):
    pass


class Meter:
    """Counts calls and cost through the clients' usage events and stops before a cap is passed."""

    def __init__(self, name: str, max_calls: int, max_inr: float, out: Callable[[str], None]) -> None:
        self.name, self.max_calls, self.max_inr, self.out = name, max_calls, max_inr, out
        self.calls = 0
        self.cost = 0.0
        self.tokens = 0
        self.by_model: dict[str, list[float]] = {}  # model -> [tokens, cost_inr]

    def __call__(self, event) -> None:
        self.calls += 1
        self.cost += event.cost_inr
        entry = self.by_model.setdefault(event.model, [0, 0.0])
        entry[1] += event.cost_inr
        if event.unit == "tokens":
            self.tokens += int(event.units)
            entry[0] += int(event.units)

    def model_usage(self, model: str) -> tuple[int, float]:
        tokens, cost = self.by_model.get(model, [0, 0.0])
        return int(tokens), cost

    def before_call(self, estimate_inr: float = 0.0) -> None:
        if self.calls >= self.max_calls or self.cost + estimate_inr > self.max_inr:
            raise CapReached(f"{self.name}: cap reached ({self.calls} calls, INR {self.cost:.4f})")

    def summary(self) -> str:
        return f"{self.name}: {self.calls} call(s), {self.tokens} tokens, about INR {self.cost:.4f} (caps {self.max_calls} calls, INR {self.max_inr:.2f})"


def _err_text(err: Exception) -> str:
    return (f"{type(err).__name__} status={getattr(err, 'status_code', None)} "
            f"code={getattr(err, 'error_code', None)} request_id={getattr(err, 'request_id', None)}")


def check_open_weight(settings, out, meter, *, models, languages, write_to, factories) -> int:
    from app.ai.sarvam.generation_pipeline import CheckedQuestionPipeline
    from app.ai.sarvam.model_listing import list_models
    from app.ai.sarvam.model_registry import GENERATION_MODELS
    from app.ai.sarvam.usage import TOKEN_PRICING
    from app.content import load_passages

    failures = 0
    listed = factories.get("list_models", list_models)(settings)
    for m in [*models, "sarvam-prism"]:
        info = listed.get(m)
        if info is None:
            failures += 1
            out(f"[FAIL] model list: {m} is not in GET /v2/models")
        else:
            out(f"[PASS] model list: {m} access={info.get('access')} reasoning={info.get('reasoning')}")
    from app.ai.sarvam import SarvamDecisionsClient

    # Tests pass factories that take the meter, so fake clients report usage the same way real ones do.
    chat = factories["chat"](meter) if "chat" in factories else SarvamChatClient(
        settings=settings, retry=RetryPolicy(max_attempts=1), pricing_by_model=TOKEN_PRICING, on_usage=meter
    )
    prism = factories["prism"](meter) if "prism" in factories else SarvamDecisionsClient(
        settings=settings, retry=RetryPolicy(max_attempts=1), on_usage=meter
    )
    passages = {p.id: p for p in load_passages()}
    records = []
    for model in models:
        if model not in GENERATION_MODELS:
            out(f"[FAIL] {model}: not in model_registry.py")
            failures += 1
            continue
        for lang in languages:
            passage = passages[OPEN_WEIGHT_PASSAGES.get(lang) or next(p.id for p in passages.values() if p.language == lang)]
            try:
                meter.before_call(0.5)
                before_model = meter.model_usage(model)
                before_prism = meter.model_usage("sarvam-prism")
                result = CheckedQuestionPipeline(chat, prism).generate(lang, passage.text, count=3, only_model=model)
            except CapReached as err:
                out(f"[SKIP] {err}")
                return failures + 1
            except Exception as err:  # noqa: BLE001
                failures += 1
                out(f"[FAIL] {model} {lang}: {_err_text(err)}")
                continue
            rep = result.reports.get(model)
            out(f"[{'PASS' if result.candidates else 'FAIL'}] {model} {lang}: kept {len(result.candidates)} "
                f"(valid {rep.valid}, grounded {rep.grounded}, Prism passed {rep.prism_passed}, "
                f"Prism reached={result.prism_checked})")
            failures += 0 if result.candidates else 1
            # The model's own usage, so run_eval compares models fairly; the Prism checks are listed apart.
            after_model, after_prism = meter.model_usage(model), meter.model_usage("sarvam-prism")
            records.append({
                "passage_id": passage.id, "model": model,
                "usage": {"tokens": after_model[0] - before_model[0],
                          "cost_inr": round(after_model[1] - before_model[1], 6),
                          "prism_tokens": after_prism[0] - before_prism[0],
                          "prism_cost_inr": round(after_prism[1] - before_prism[1], 6)},
                "questions": [{"prompt": c.question.prompt, "options": list(c.question.options),
                               "answer_index": c.question.answer_index, "explanation": c.question.explanation,
                               "evidence": c.evidence, "prism_probability": c.prism_probability}
                              for c in result.candidates],
            })
    if write_to:
        Path(write_to).write_text(json.dumps({"candidates": records}, ensure_ascii=False, indent=2), encoding="utf-8")
        out(f"Wrote {len(records)} run record(s) to {write_to}. Score them with:")
        out(f"  python eval/run_eval.py --model <model> --candidates {write_to}")
    return failures


def check_prism(settings, out, meter, factories) -> int:
    from app.ai.sarvam import SarvamDecisionsClient

    client = factories["prism"](meter) if "prism" in factories else SarvamDecisionsClient(settings=settings, retry=RetryPolicy(max_attempts=1), on_usage=meter)
    meter.before_call(0.01)
    try:
        d = client.yes_no("The Mouse freed the Lion by gnawing the rope.", {"freed": "Did the Mouse free the Lion?",
                                                                            "flew": "Did the Mouse fly away?"})
    except Exception as err:  # noqa: BLE001
        out(f"[FAIL] prism: {_err_text(err)}")
        return 1
    ok = d.answers["freed"] > 0.5 > d.answers["flew"]
    out(f"[{'PASS' if ok else 'FAIL'}] prism: freed={d.answers['freed']:.3f} flew={d.answers['flew']:.3f} "
        f"input_tokens={d.input_tokens}")
    return 0 if ok else 1


def check_tts(settings, out, meter, languages, out_dir, factories) -> int:
    from app.ai.sarvam import SarvamTTSClient

    client = factories["tts"](meter) if "tts" in factories else SarvamTTSClient(settings=settings, retry=RetryPolicy(max_attempts=1), on_usage=meter)
    samples = {"en": "Reading is a skill you can train.", "ta": "வாசிப்பு பயிற்சியால் வளரும் திறன்.",
               "hi": "पढ़ना एक कौशल है।", "or": "ପଢ଼ିବା ଏକ କୌଶଳ।"}
    failures = 0
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    for lang in languages:
        text = samples.get(lang, samples["en"])
        try:
            meter.before_call(len(text) / 1000 * 2)
            result = client.synthesize(text, language=lang)
        except CapReached as err:
            out(f"[SKIP] {err}")
            return failures + 1
        except Exception as err:  # noqa: BLE001
            failures += 1
            out(f"[FAIL] tts {lang}: {_err_text(err)}")
            continue
        path = Path(out_dir) / f"tts-{lang}.wav"
        path.write_bytes(b"".join(c.audio for c in result.chunks))
        out(f"[PASS] tts {lang}: speaker={result.speaker} {path.stat().st_size} bytes -> {path}")
    return failures


def check_stt(settings, out, meter, wav_path, language, factories) -> int:
    import wave

    from app.ai.sarvam import SarvamBatchSTTClient

    path = Path(wav_path)
    if not path.is_file():
        out(f"[FAIL] stt: {path} not found")
        return 1
    with wave.open(str(path), "rb") as w:
        seconds = w.getnframes() / float(w.getframerate())
    client = factories["stt"](meter) if "stt" in factories else SarvamBatchSTTClient(settings=settings, retry=RetryPolicy(max_attempts=1), on_usage=meter)
    try:
        meter.before_call(seconds / 60 * 0.49)
        result = client.transcribe_file(path, language=language, audio_seconds=seconds)
    except CapReached as err:
        out(f"[SKIP] {err}")
        return 1
    except Exception as err:  # noqa: BLE001
        out(f"[FAIL] stt: {_err_text(err)}")
        return 1
    out(f"[PASS] stt: job={result.job_id} {seconds:.1f}s, {len(result.transcript.split())} words transcribed")
    out(f"       transcript: {' '.join(result.transcript.split())[:120]}")
    return 0


def check_translate(settings, out, meter, factories) -> int:
    from app.ai.sarvam import SarvamTranslateClient

    client = factories["translate"](meter) if "translate" in factories else SarvamTranslateClient(settings=settings, retry=RetryPolicy(max_attempts=1), on_usage=meter)
    failures = 0
    for text, src, tgt in [("A kindness is never wasted.", "en", "ta"), ("A kindness is never wasted.", "en", "or")]:
        try:
            meter.before_call(len(text) / 1000 * 2)
            r = client.translate(text, source=src, target=tgt)
        except CapReached as err:
            out(f"[SKIP] {err}")
            return failures + 1
        except Exception as err:  # noqa: BLE001
            failures += 1
            out(f"[FAIL] translate {src}->{tgt}: {_err_text(err)}")
            continue
        out(f"[PASS] translate {src}->{tgt} ({r.target_code}): {r.text[:80]}")
    return failures


def run_products(args, settings, out, factories) -> int:
    chosen = [k for k in ("open_weight", "prism", "tts", "stt", "translate") if getattr(args, k)]
    if not args.yes:
        for k in chosen:
            calls, inr = PRODUCT_CAPS[k]
            out(f"--{k.replace('_', '-')}: up to {calls} real request(s), at most INR {inr:.2f}.")
        if input("Type yes to continue: ").strip().lower() != "yes":
            out("Cancelled. Nothing was sent.")
            return 2
    failures = 0
    meters = []
    for k in chosen:
        meter = Meter(k, *PRODUCT_CAPS[k], out)
        meters.append(meter)
        if k == "open_weight":
            failures += check_open_weight(settings, out, meter, models=args.models.split(","),
                                          languages=args.languages.split(","), write_to=args.write_candidates,
                                          factories=factories)
        elif k == "prism":
            failures += check_prism(settings, out, meter, factories)
        elif k == "tts":
            failures += check_tts(settings, out, meter, args.languages.split(","), args.out_dir, factories)
        elif k == "stt":
            failures += check_stt(settings, out, meter, args.stt, args.stt_language, factories)
        elif k == "translate":
            failures += check_translate(settings, out, meter, factories)
    for m in meters:
        out(m.summary())
    out("All checks passed." if failures == 0 else f"{failures} check(s) failed.")
    return 0 if failures == 0 else 1


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    client: SarvamChatClient | None = None,
    out: Callable[[str], None] = print,
    factories: dict | None = None,
) -> int:
    parser = argparse.ArgumentParser(description="Check the Sarvam integration with your real key.")
    parser.add_argument("--yes", action="store_true", help="do not ask before sending requests")
    parser.add_argument("--open-weight", dest="open_weight", action="store_true",
                        help="list models, then draft questions with each open-weight model (records a run file)")
    parser.add_argument("--models", default="glm5.3-flash,deepseekv4.1-flash-1214")
    parser.add_argument("--languages", default="en,ta")
    parser.add_argument("--write-candidates", dest="write_candidates", help="JSON run file for eval/run_eval.py --model")
    parser.add_argument("--prism", action="store_true", help="one Sarvam Prism decision")
    parser.add_argument("--tts", action="store_true", help="one Bulbul sample per language in --languages (max 2)")
    parser.add_argument("--out-dir", dest="out_dir", default=str(Path(__file__).resolve().parents[1] / "backend" / "data" / "verify"))
    parser.add_argument("--stt", metavar="WAV", help="one Saaras v4 batch job for this WAV file")
    parser.add_argument("--stt-language", dest="stt_language", default="en")
    parser.add_argument("--translate", action="store_true", help="two short Mayura translations")
    args = parser.parse_args(argv)

    settings = settings or get_settings()
    out(f"{ENV_VAR_NAME}: {'configured' if settings.ai_configured else 'missing'}")
    if not settings.ai_configured:
        out("Set the key in the root .env file or the environment, then run this again.")
        return 2

    if args.open_weight or args.prism or args.tts or args.stt or args.translate:
        return run_products(args, settings, out, factories or {})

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
