"""Tests for eval/run_eval.py. Offline: reads local files only."""

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "eval" / "run_eval.py"
spec = importlib.util.spec_from_file_location("run_eval", SCRIPT)
run_eval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_eval)

from app.content import load_passages  # noqa: E402

PASSAGES = load_passages()
EN = next(p for p in PASSAGES if p.language == "en")
TA = next(p for p in PASSAGES if p.language == "ta")


def run(argv):
    lines = []
    code = run_eval.main(argv, out=lines.append)
    return code, "\n".join(lines)


def good_question():
    return {
        "prompt": "What woke the Lion from his nap?",
        "options": ["A shout", "The Mouse", "Rain", "A roar"],
        "answer_index": 1,
        "explanation": "The Mouse ran across his face.",
    }


def write(tmp_path, candidates):
    path = tmp_path / "candidates.json"
    path.write_text(json.dumps({"candidates": candidates}, ensure_ascii=False), encoding="utf-8")
    return path


def test_manifest_matches_thresholds_and_gold_passes():
    code, output = run([])
    assert code == 0
    assert "[PASS] en" in output and "[PASS] ta" in output


def test_good_candidate_passes(tmp_path):
    path = write(tmp_path, [{"passage_id": EN.id, "questions": [good_question()]}])
    code, output = run(["--candidates", str(path)])
    assert code == 0, output


def test_english_questions_for_tamil_passage_fail(tmp_path):
    path = write(tmp_path, [{"passage_id": TA.id, "questions": [good_question()]}])
    code, output = run(["--candidates", str(path)])
    assert code == 1
    assert "wrong_script" in output


def test_bad_answer_index_and_missing_field_fail(tmp_path):
    bad = good_question() | {"answer_index": 9}
    missing = {"prompt": "What is it about here?"}
    path = write(tmp_path, [{"passage_id": EN.id, "questions": [bad, missing]}])
    code, output = run(["--candidates", str(path)])
    assert code == 1
    assert "bad_answer_index" in output
    assert "missing or wrongly typed fields" in output


def test_threshold_allows_one_failure_in_ten(tmp_path):
    questions = [good_question()] * 9 + [good_question() | {"answer_index": 9}]
    path = write(tmp_path, [{"passage_id": EN.id, "questions": questions}])
    code, _ = run(["--candidates", str(path)])
    assert code == 0  # 90% meets candidate_min_pass_rate 0.9


def test_unknown_passage_is_input_error(tmp_path):
    path = write(tmp_path, [{"passage_id": "nope", "questions": []}])
    code, output = run(["--candidates", str(path)])
    assert code == 2 and "unknown passage" in output


def test_unreadable_candidate_file_is_input_error(tmp_path):
    code, output = run(["--candidates", str(tmp_path / "missing.json")])
    assert code == 2 and "Cannot read candidate file" in output


def test_gold_check_catches_wrong_script_passage():
    broken = EN.model_copy(update={"text": "தமிழ் உரை மட்டும் இங்கே உள்ளது."})
    stats = run_eval.check_gold([broken], [], "reviewed")
    assert stats["en"]["failed"] == 1
