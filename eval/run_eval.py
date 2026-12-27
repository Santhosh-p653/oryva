"""Offline evaluation of question quality. Makes no network calls and never reads the API key.

Two modes:
- Gold check (default): checks the reviewed curated questions against the same script rules the generator
  uses, and that every passage matches its language label. This guards the gold set itself.
- Candidate check (--candidates FILE): scores generated questions saved in a JSON file against those rules.
  The file is produced by hand or by a later script; this tool never calls Sarvam.

Candidate file shape:
    {"candidates": [{"passage_id": "...", "questions": [
        {"prompt": "...", "options": ["...", "...", "...", "..."], "answer_index": 0, "explanation": "..."}]}]}

What it can and cannot tell you: it checks structure, script and (as a weak, informational signal) whether
the correct option's words appear in the passage. It does not judge grammar, meaning or difficulty; that
needs a native-speaker review.

Usage (from the repo root, with the venv active):
    python eval/run_eval.py
    python eval/run_eval.py --candidates path/to/candidates.json

Exit codes: 0 all thresholds met, 1 a threshold was missed or a check failed, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.content import PassageIn, QuestionIn, load_passages, load_questions  # noqa: E402
from app.languages import REGISTRY, GeneratedQuestion, evaluate_question, passage_matches_language, script_ratio  # noqa: E402
from app.text_metrics import normalize  # noqa: E402

DEFAULT_MANIFEST = REPO_ROOT / "eval" / "dataset" / "v1" / "manifest.json"
EXPECTED_OPTIONS = 4


class InputError(Exception):
    """Bad manifest, content or candidate file. Message is safe to print."""


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        raise InputError(f"Cannot read manifest {path}: {err.__class__.__name__}") from None
    for key in ("gold", "thresholds"):
        if not isinstance(data.get(key), dict):
            raise InputError(f"Manifest is missing '{key}'")
    return data


def _tokens(text: str) -> set[str]:
    out = set()
    for raw in normalize(text).lower().split():
        token = "".join(ch for ch in raw if unicodedata.category(ch)[0] in "LMN")
        if token:
            out.add(token)
    return out


def check_gold(passages: list[PassageIn], questions: list[QuestionIn], review_status: str) -> dict:
    """Returns {language: {"checked": n, "failed": n, "problems": [str]}}."""
    by_id = {p.id: p for p in passages}
    stats: dict[str, dict] = defaultdict(lambda: {"checked": 0, "failed": 0, "problems": []})

    for p in passages:
        spec = REGISTRY.get(p.language)
        s = stats[p.language]
        if spec is None or not passage_matches_language(p.text, spec):
            s["problems"].append(f"passage {p.id}: text does not match language '{p.language}'")
            s["failed"] += 1
        s["checked"] += 1

    for q in questions:
        if q.review_status != review_status:
            continue
        passage = by_id.get(q.passage_id)
        if passage is None:
            raise InputError(f"Question {q.id} refers to unknown passage {q.passage_id}")
        spec = REGISTRY.get(passage.language)
        s = stats[passage.language]
        s["checked"] += 1
        problems: list[str] = []
        if len(q.options) != EXPECTED_OPTIONS:
            problems.append(f"{q.id}: has {len(q.options)} options, expected {EXPECTED_OPTIONS}")
        if spec is not None:
            for name, text in [("prompt", q.prompt), *[(f"option {i}", o) for i, o in enumerate(q.options)]]:
                ratio = script_ratio(text, spec)
                if ratio is not None and ratio < spec.validation.min_script_ratio:
                    problems.append(f"{q.id}: {name} has only {ratio:.0%} {spec.validation.script_name} letters")
        else:
            problems.append(f"{q.id}: language '{passage.language}' is not in the registry")
        if problems:
            s["failed"] += 1
            s["problems"].extend(problems)
    return dict(stats)


def check_candidates(data: object, passages: list[PassageIn]) -> dict:
    """Returns {language: {"checked", "failed", "problems", "low_overlap"}}."""
    if not isinstance(data, dict) or not isinstance(data.get("candidates"), list):
        raise InputError("Candidate file must be an object with a 'candidates' list")
    by_id = {p.id: p for p in passages}
    stats: dict[str, dict] = defaultdict(lambda: {"checked": 0, "failed": 0, "problems": [], "low_overlap": 0})

    for ci, item in enumerate(data["candidates"], start=1):
        if not isinstance(item, dict) or not isinstance(item.get("questions"), list):
            raise InputError(f"Candidate {ci} needs 'passage_id' and a 'questions' list")
        passage = by_id.get(item.get("passage_id"))
        if passage is None:
            raise InputError(f"Candidate {ci} refers to an unknown passage")
        spec = REGISTRY.get(passage.language)
        s = stats[passage.language]
        passage_tokens = _tokens(passage.text)
        for qi, raw in enumerate(item["questions"], start=1):
            label = f"candidate {ci} question {qi}"
            s["checked"] += 1
            try:
                gq = GeneratedQuestion(
                    prompt=normalize(raw["prompt"]).strip(),
                    options=tuple(normalize(o).strip() for o in raw["options"]),
                    answer_index=raw["answer_index"],
                    explanation=normalize(raw["explanation"]).strip(),
                )
            except (KeyError, TypeError, AttributeError):
                s["failed"] += 1
                s["problems"].append(f"{label}: missing or wrongly typed fields")
                continue
            if spec is None:
                s["failed"] += 1
                s["problems"].append(f"{label}: language '{passage.language}' is not in the registry")
                continue
            report = evaluate_question(gq, spec)
            if not report.passed:
                s["failed"] += 1
                s["problems"].extend(f"{label}: {i.code} ({i.field})" for i in report.errors)
                continue
            answer = _tokens(gq.options[gq.answer_index])
            if answer and not answer & passage_tokens:
                s["low_overlap"] += 1  # informational only
    return dict(stats)


def check_model_run(data: object, passages: list[PassageIn], model: str, prism_threshold: float = 0.9) -> dict:
    """Per-language report for one model from a recorded generation run (ADR-008). Still offline.

    The run file comes from `scripts/verify_sarvam.py --open-weight --write-candidates FILE`, which the owner
    runs. Each candidate item has "model", "usage" {"tokens", "cost_inr"}, and questions with "evidence" and
    "prism_probability" (null if Prism was not reached). Returns {language: {...}}.
    """
    from app.ai.sarvam.generation_pipeline import evidence_in_passage

    if not isinstance(data, dict) or not isinstance(data.get("candidates"), list):
        raise InputError("Candidate file must be an object with a 'candidates' list")
    by_id = {p.id: p for p in passages}
    stats: dict[str, dict] = defaultdict(
        lambda: {"checked": 0, "failed": 0, "problems": [], "grounded": 0, "prism_checked": 0, "prism_passed": 0,
                 "tokens": 0, "cost_inr": 0.0, "requests": 0}
    )
    for ci, item in enumerate(data["candidates"], start=1):
        if not isinstance(item, dict) or item.get("model") != model:
            continue
        passage = by_id.get(item.get("passage_id"))
        if passage is None or not isinstance(item.get("questions"), list):
            raise InputError(f"Candidate {ci} refers to an unknown passage or has no questions")
        spec = REGISTRY.get(passage.language)
        s = stats[passage.language]
        usage = item.get("usage") or {}
        s["requests"] += 1
        s["tokens"] += int(usage.get("tokens") or 0)
        s["cost_inr"] += float(usage.get("cost_inr") or 0.0)
        for qi, raw in enumerate(item["questions"], start=1):
            label = f"candidate {ci} question {qi}"
            s["checked"] += 1
            try:
                gq = GeneratedQuestion(
                    prompt=normalize(raw["prompt"]).strip(),
                    options=tuple(normalize(o).strip() for o in raw["options"]),
                    answer_index=raw["answer_index"],
                    explanation=normalize(raw["explanation"]).strip(),
                )
                evidence = str(raw.get("evidence") or "")
            except (KeyError, TypeError, AttributeError):
                s["failed"] += 1
                s["problems"].append(f"{label}: missing or wrongly typed fields")
                continue
            if spec is None or not evaluate_question(gq, spec).passed:
                s["failed"] += 1
                s["problems"].append(f"{label}: failed the structure or script check")
                continue
            if evidence_in_passage(evidence, passage.text):
                s["grounded"] += 1
            p = raw.get("prism_probability")
            if isinstance(p, (int, float)):
                s["prism_checked"] += 1
                s["prism_passed"] += float(p) >= prism_threshold
    return dict(stats)


def report_model(stats: dict, model: str, thresholds: dict, out: Callable[[str], None]) -> bool:
    valid_min = float(thresholds.get("candidate_min_pass_rate", 0.9))
    grounded_min = float(thresholds.get("model_min_grounding_rate", 0.9))
    prism_min = float(thresholds.get("model_min_prism_pass_rate", 0.6))
    out(f"Model {model}")
    if not stats:
        out("  no recorded candidates for this model")
        return False
    passing = []
    for language in sorted(stats):
        s = stats[language]
        valid = s["checked"] - s["failed"]
        validity = valid / s["checked"] if s["checked"] else 0.0
        grounding = s["grounded"] / valid if valid else 0.0
        prism = s["prism_passed"] / s["prism_checked"] if s["prism_checked"] else None
        met = validity >= valid_min and grounding >= grounded_min and (prism is None or prism >= prism_min)
        met = met and s["prism_checked"] > 0  # Prism must have been reached to enable a language
        if met:
            passing.append(language)
        prism_text = "not reached" if prism is None else f"{prism:.0%}"
        out(
            f"  [{'PASS' if met else 'FAIL'}] {language}: validity {validity:.0%} ({valid}/{s['checked']}), "
            f"grounding {grounding:.0%}, Prism pass {prism_text}, {s['requests']} requests, "
            f"{s['tokens']} tokens, Rs {s['cost_inr']:.4f}"
        )
        for problem in s["problems"]:
            out(f"      - {problem}")
    out(
        "  To enable: add "
        + (", ".join(f'"{x}"' for x in passing) if passing else "no language")
        + f" to enabled_languages of {model} in backend/app/ai/sarvam/model_registry.py"
    )
    return bool(passing) and len(passing) == len(stats)


def _rate(stat: dict) -> float:
    return 1.0 if stat["checked"] == 0 else (stat["checked"] - stat["failed"]) / stat["checked"]


def report(stats: dict, threshold: float, title: str, out: Callable[[str], None]) -> bool:
    ok = bool(stats)
    out(title)
    if not stats:
        out("  nothing to check")
    for language in sorted(stats):
        s = stats[language]
        rate = _rate(s)
        met = rate >= threshold
        ok = ok and met
        extra = f", answer words not in passage: {s['low_overlap']} (informational)" if "low_overlap" in s else ""
        out(f"  [{'PASS' if met else 'FAIL'}] {language}: {s['checked'] - s['failed']}/{s['checked']} ok ({rate:.0%}, needs {threshold:.0%}){extra}")
        for problem in s["problems"]:
            out(f"      - {problem}")
    return ok


def main(argv: list[str] | None = None, *, out: Callable[[str], None] = print) -> int:
    parser = argparse.ArgumentParser(description="Offline question-quality evaluation (no network).")
    parser.add_argument("--candidates", type=Path, help="JSON file of generated questions to score")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument(
        "--model",
        help="Report one model's recorded run per language (validity, grounding, Prism, tokens, cost). "
        "Needs --candidates with a run file from scripts/verify_sarvam.py --open-weight --write-candidates.",
    )
    args = parser.parse_args(argv)
    if args.model and args.candidates is None:
        out("Input error: --model needs --candidates")
        return 2

    try:
        manifest = load_manifest(args.manifest)
        gold = manifest["gold"]
        thresholds = manifest["thresholds"]
        passages = load_passages(REPO_ROOT / gold["passages"])
        questions = load_questions(REPO_ROOT / gold["questions"], {p.id for p in passages})
        ok = report(
            check_gold(passages, questions, gold["review_status"]),
            float(thresholds["gold_min_pass_rate"]),
            "Gold set (reviewed curated questions)",
            out,
        )
        if args.candidates is not None:
            try:
                data = json.loads(args.candidates.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as err:
                raise InputError(f"Cannot read candidate file: {err.__class__.__name__}") from None
            if args.model:
                ok = report_model(check_model_run(data, passages, args.model), args.model, thresholds, out) and ok
            else:
                ok = (
                    report(
                        check_candidates(data, passages),
                        float(thresholds["candidate_min_pass_rate"]),
                        "Candidates",
                        out,
                    )
                    and ok
                )
    except (InputError, ValueError, KeyError) as err:
        out(f"Input error: {err}")
        return 2
    out("Result: " + ("all thresholds met" if ok else "a threshold was missed"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
