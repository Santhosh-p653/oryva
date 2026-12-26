"""Multilingual question generation: registry, validation, generator, stats and the probe script.

No network: respx intercepts every HTTP call. The fixtures are synthetic (see multilingual_fixtures.py).
"""

import importlib.util
import json
from dataclasses import replace
from pathlib import Path

import httpx
import pytest
import respx
from multilingual_fixtures import CODES, FIXTURES, passage, question_json
from sqlalchemy.orm import Session

from app.ai.sarvam import (
    CallRateLimiter,
    GenerationStats,
    QuestionGenerator,
    RetryPolicy,
    SarvamChatClient,
    SarvamTransientError,
)
from app.ai.sarvam.question_generation import build_messages, parse_questions
from app.config import SecretStr, Settings
from app.db import Base, make_engine, make_session_factory
from app.languages import (
    REGISTRY,
    GeneratedQuestion,
    LanguageError,
    LanguageRegistry,
    SarvamSupport,
    ValidationConfig,
    evaluate_question,
    passage_matches_language,
    register_validator,
    script_ratio,
)
from app.languages import validation as validation_module
from app.models import Passage

FAKE = "test-key-do-not-use"
URL = "https://api.sarvam.ai/v2/chat/completions"
TARGETS = ["en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "or"]
SETTINGS = Settings(sarvam_api_key=SecretStr(FAKE))

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "verify_sarvam_languages.py"
_spec = importlib.util.spec_from_file_location("verify_sarvam_languages", SCRIPT)
probe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probe)


def reply(text, finish_reason="stop", tokens=100):
    return httpx.Response(
        200,
        json={
            "id": "r1",
            "choices": [
                {"finish_reason": finish_reason, "index": 0, "message": {"content": text, "role": "assistant"}}
            ],
            "created": 1,
            "model": "sarvam-105b",
            "object": "chat.completion",
            "usage": {"prompt_tokens": 50, "completion_tokens": tokens - 50, "total_tokens": tokens},
        },
    )


def make_client():
    return SarvamChatClient(
        settings=SETTINGS,
        retry=RetryPolicy(max_attempts=1),
        limiter=CallRateLimiter(1000, 1.0),
        sleep=lambda s: None,
    )


def all_verified() -> LanguageRegistry:
    """A registry where every language is verified, to test the generation path for each."""
    reg = LanguageRegistry()
    for s in reg.all():
        reg.register(replace(s, sarvam_support=SarvamSupport.VERIFIED, verified_on="test"))
    return reg


def with_unverified(*codes: str) -> LanguageRegistry:
    """A registry where the given languages are unverified, to test the refusal path."""
    reg = LanguageRegistry()
    for code in codes:
        reg.register(replace(reg.get(code), sarvam_support=SarvamSupport.UNVERIFIED, verified_on=None))
    return reg


def question(code: str) -> GeneratedQuestion:
    _, prompt, options, index, explanation = FIXTURES[code]
    return GeneratedQuestion(prompt, tuple(options), index, explanation)


# ---- registry -------------------------------------------------------------------------------


def test_registry_holds_all_target_languages():
    assert sorted(s.code for s in REGISTRY.all()) == sorted(TARGETS)
    for s in REGISTRY.all():
        assert s.name and s.native_name and s.sarvam_code
        assert s.validation.script_ranges
        assert s.support_evidence


def test_all_probed_languages_are_available_by_default():
    # Every language passed scripts/verify_sarvam_languages.py on 2026-12-26 (ADR-006).
    assert sorted(s.code for s in REGISTRY.available()) == sorted(TARGETS)
    for s in REGISTRY.all():
        assert s.sarvam_support is SarvamSupport.VERIFIED
        assert s.verified_on


def test_odia_uses_od_in_for_chat_metadata():
    assert REGISTRY.get("or").sarvam_code == "od-IN"


@pytest.mark.parametrize("code", ["hi", "te", "kn", "ml", "bn", "mr", "gu", "pa", "or"])
def test_unverified_language_returns_structured_error(code):
    reg = with_unverified(code)
    with pytest.raises(LanguageError) as info:
        reg.require_available(code)
    body = info.value.to_dict()["error"]
    assert body["code"] == "language_not_verified"
    assert body["language"] == code
    assert body["details"]["model"] == "sarvam-105b"
    assert body["details"]["endpoint"] == "/v2/chat/completions"
    assert code not in body["details"]["available_languages"]
    assert len(body["details"]["available_languages"]) == len(TARGETS) - 1
    assert body["message"]


def test_unknown_and_unsupported_languages_have_distinct_codes():
    with pytest.raises(LanguageError) as unknown:
        REGISTRY.require_available("xx")
    assert unknown.value.code == "language_unknown"

    reg = LanguageRegistry()
    reg.register(replace(reg.get("hi"), sarvam_support=SarvamSupport.UNSUPPORTED))
    with pytest.raises(LanguageError) as unsupported:
        reg.require_available("hi")
    assert unsupported.value.code == "language_not_supported"


def test_registries_do_not_share_state():
    other = LanguageRegistry()
    other.register(replace(other.get("hi"), sarvam_support=SarvamSupport.UNVERIFIED))
    assert REGISTRY.get("hi").generation_available


# ---- validation -----------------------------------------------------------------------------


@pytest.mark.parametrize("code", CODES)
def test_fixture_passage_and_question_pass_their_own_language_checks(code):
    spec = REGISTRY.get(code)
    assert passage_matches_language(passage(code), spec)
    report = evaluate_question(question(code), spec)
    assert report.passed, report.errors
    assert report.warnings == ()
    assert report.min_script_ratio >= spec.validation.min_script_ratio


@pytest.mark.parametrize("code", [c for c in CODES if c not in ("hi", "mr")])
def test_text_in_another_script_is_rejected(code):
    spec = REGISTRY.get(code)
    other = "ta" if code != "ta" else "te"
    assert not passage_matches_language(passage(other), spec)
    report = evaluate_question(question(other), spec)
    assert not report.passed
    assert {i.code for i in report.errors} == {"wrong_script"}


def test_english_questions_for_an_indic_language_are_rejected():
    report = evaluate_question(question("en"), REGISTRY.get("hi"))
    assert not report.passed
    assert "wrong_script" in {i.code for i in report.errors}


def test_script_ratio_ignores_digits_and_punctuation():
    assert script_ratio("123 ... ?", REGISTRY.get("hi")) is None
    assert script_ratio("नदी 123", REGISTRY.get("hi")) == 1.0


def test_structure_errors():
    spec = REGISTRY.get("en")
    good = question("en")
    cases = {
        "duplicate_options": replace(good, options=("Rice", "Rice", "Tea", "Cotton")),
        "bad_answer_index": replace(good, answer_index=4),
        "empty_field": replace(good, explanation=" "),
        "option_count": replace(good, options=("Rice",)),
        "too_short": replace(good, prompt="Why?"),
        "too_long": replace(good, prompt="word " * 200),
    }
    for code, bad in cases.items():
        assert code in {i.code for i in evaluate_question(bad, spec).errors}, code


def test_hindi_marathi_confusion_is_a_warning_not_an_error():
    marathi = question("mr")
    marathi = replace(marathi, explanation="हा भात आहे आणि हे पीक आहे आणि ही नदी आहे.")
    report = evaluate_question(marathi, REGISTRY.get("hi"))
    assert report.passed
    assert [i.code for i in report.warnings] == ["possible_language_confusion"]
    assert evaluate_question(marathi, REGISTRY.get("mr")).warnings == ()


def test_new_validator_can_be_added_for_one_language():
    @register_validator("test_no_question_mark")
    def _no_q(q, spec):
        return [validation_module.Issue("has_qmark", "error", "prompt", "no")] if "?" in q.prompt else []

    try:
        reg = LanguageRegistry()
        base = reg.get("en")
        strict = replace(
            base,
            validation=replace(base.validation, validators=base.validation.validators + ("test_no_question_mark",)),
        )
        assert "has_qmark" in {i.code for i in evaluate_question(question("en"), strict).errors}
        assert evaluate_question(question("en"), base).passed
    finally:
        validation_module.VALIDATORS.pop("test_no_question_mark")


def test_unknown_validator_name_fails_loudly():
    base = REGISTRY.get("en")
    bad = replace(base, validation=replace(base.validation, validators=("nope",)))
    with pytest.raises(ValueError):
        evaluate_question(question("en"), bad)


def test_validation_config_is_per_language():
    assert isinstance(REGISTRY.get("ta").validation, ValidationConfig)
    assert REGISTRY.get("ta").validation.script_name == "Tamil"
    assert REGISTRY.get("hi").validation.script_ranges == REGISTRY.get("mr").validation.script_ranges


# ---- parsing and prompts --------------------------------------------------------------------


def test_parse_accepts_code_fences_and_rejects_bad_shapes():
    text = "```json\n" + question_json("hi") + "\n```"
    assert parse_questions(text, 1)[0].options[0] == "धान"
    for bad in ["not json", "{}", '{"questions": []}', '{"questions": [1]}', question_json("hi", 2)]:
        with pytest.raises(ValueError):
            parse_questions(bad, 1)
    wrong_type = json.dumps({"questions": [{"prompt": "a b c", "options": ["x", "y"], "answer_index": True,
                                            "explanation": "e"}]})
    with pytest.raises(ValueError):
        parse_questions(wrong_type, 1)


def test_prompt_names_the_language_and_forbids_translation():
    system = build_messages(REGISTRY.get("te"), passage("te"), 3)[0]["content"]
    assert "Telugu" in system and "తెలుగు" in system
    assert "Do not translate" in system
    user = build_messages(REGISTRY.get("te"), passage("te"), 3)[1]["content"]
    assert passage("te") in user  # the passage is sent as stored


# ---- generator ------------------------------------------------------------------------------


@pytest.mark.parametrize("code", TARGETS)
def test_generates_in_the_passage_language_for_every_target_language(code):
    gen = QuestionGenerator(make_client(), registry=all_verified())
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=reply(question_json(code, 3)))
        result = gen.generate(code, passage(code), count=3)

    assert result.language == code
    assert len(result.questions) == 3
    assert all(r.passed for r in result.reports)
    sent = json.loads(route.calls[0].request.content)
    assert sent["model"] == "sarvam-105b"
    assert sent["reasoning_effort"] == "none"
    assert sent["max_tokens"] == 4000
    assert REGISTRY.get(code).name in sent["messages"][0]["content"]
    assert sent["messages"][1]["content"].count(passage(code)) == 1  # only the original passage, no translation
    assert route.call_count == 1
    assert gen.stats.snapshot()[code]["successes"] == 1


def test_unverified_language_makes_no_request_and_is_counted_as_rejected():
    gen = QuestionGenerator(make_client(), registry=with_unverified("hi"))
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        with pytest.raises(LanguageError) as info:
            gen.generate("hi", passage("hi"))
    assert route.call_count == 0
    assert info.value.code == "language_not_verified"
    snap = gen.stats.snapshot()["hi"]
    assert snap["rejected"] == 1 and snap["attempts"] == 0 and snap["success_rate"] is None


def test_default_registry_still_generates_for_verified_tamil():
    gen = QuestionGenerator(make_client())
    with respx.mock() as router:
        router.post(URL).mock(return_value=reply(question_json("ta", 3)))
        assert gen.generate("ta", passage("ta")).language == "ta"


def test_passage_in_the_wrong_script_is_not_sent_or_translated():
    gen = QuestionGenerator(make_client(), registry=all_verified())
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        with pytest.raises(LanguageError) as info:
            gen.generate("ta", passage("en"))
    assert route.call_count == 0
    assert info.value.code == "passage_language_mismatch"
    assert gen.stats.snapshot()["ta"]["failure_reasons"] == {"passage_language_mismatch": 1}


def test_model_answering_in_english_is_a_failure_not_a_silent_pass():
    gen = QuestionGenerator(make_client(), registry=all_verified())
    with respx.mock() as router:
        router.post(URL).mock(return_value=reply(question_json("en")))
        with pytest.raises(LanguageError) as info:
            gen.generate("hi", passage("hi"), count=1)
    assert info.value.code == "quality_check_failed"
    assert info.value.details["failed"][0]["issues"][0]["code"] == "wrong_script"
    assert gen.stats.snapshot()["hi"]["failure_reasons"] == {"wrong_script": 1}


def test_unusable_output_and_api_errors_are_counted_by_reason():
    gen = QuestionGenerator(make_client(), registry=all_verified())
    with respx.mock() as router:
        router.post(URL).mock(
            side_effect=[
                reply("sorry, I cannot"),
                httpx.Response(503, json={"error": {"code": "model_overloaded", "request_id": "r9"}}),
            ]
        )
        with pytest.raises(LanguageError) as bad:
            gen.generate("ta", passage("ta"))
        with pytest.raises(SarvamTransientError):
            gen.generate("ta", passage("ta"))
    assert bad.value.code == "invalid_model_output"
    assert gen.stats.snapshot()["ta"]["failure_reasons"] == {"invalid_output": 1, "api_error": 1}


def test_stats_are_tracked_separately_per_language():
    gen = QuestionGenerator(make_client(), registry=all_verified())
    with respx.mock() as router:
        router.post(URL).mock(
            side_effect=[
                reply(question_json("ta", 3)),
                reply(question_json("ta", 3)),
                reply(question_json("en", 3)),  # English for a Hindi passage: fails
                reply(question_json("hi", 3)),
            ]
        )
        gen.generate("ta", passage("ta"))
        gen.generate("ta", passage("ta"))
        with pytest.raises(LanguageError):
            gen.generate("hi", passage("hi"))
        gen.generate("hi", passage("hi"))
    snap = gen.stats.snapshot()
    assert snap["ta"]["success_rate"] == 1.0 and snap["ta"]["attempts"] == 2
    assert snap["hi"]["success_rate"] == 0.5 and snap["hi"]["failures"] == 1
    assert "en" not in snap


def test_count_is_validated():
    gen = QuestionGenerator(make_client(), registry=all_verified())
    for bad in (0, 6, True, "3"):
        with pytest.raises(ValueError):
            gen.generate("en", passage("en"), count=bad)


@pytest.fixture
def db():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    session: Session = make_session_factory(engine)()
    yield session
    session.close()


def add_passage(db, pid, language, text):
    db.add(
        Passage(
            id=pid, language=language, title="t", text=text, word_count=10, source_title="s",
            source_author="a", source_url="https://example.com", license="test", review_status="UNREVIEWED",
        )
    )
    db.commit()


def test_language_comes_from_the_database_row(db):
    add_passage(db, "p-hi", "hi", passage("hi"))
    gen = QuestionGenerator(make_client(), registry=all_verified())
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=reply(question_json("hi", 3)))
        result = gen.generate_for_passage(db, "p-hi")
    assert result.language == "hi"
    assert "Hindi" in json.loads(route.calls[0].request.content)["messages"][0]["content"]


def test_database_passage_in_unverified_language_is_refused(db):
    add_passage(db, "p-te", "te", passage("te"))
    gen = QuestionGenerator(make_client(), registry=with_unverified("te"))
    with pytest.raises(LanguageError) as info:
        gen.generate_for_passage(db, "p-te")
    assert info.value.code == "language_not_verified"
    assert info.value.language == "te"


def test_database_passage_with_unknown_language_and_missing_passage(db):
    add_passage(db, "p-xx", "xx", "text")
    gen = QuestionGenerator(make_client())
    with pytest.raises(LanguageError) as unknown:
        gen.generate_for_passage(db, "p-xx")
    assert unknown.value.code == "language_unknown"
    with pytest.raises(LanguageError) as missing:
        gen.generate_for_passage(db, "nope")
    assert missing.value.code == "passage_not_found"


def test_generation_stats_class_starts_empty():
    assert GenerationStats().snapshot() == {}


# ---- probe script ---------------------------------------------------------------------------


def run_probe(argv, client=None, settings=SETTINGS):
    lines = []
    code = probe.main(argv, settings=settings, client=client, out=lines.append)
    return code, "\n".join(lines)


SAMPLE = {c: FIXTURES[c][1] for c in TARGETS}  # a question line in each script is enough for the check


def test_probe_passes_every_language_and_names_registry_edits():
    with respx.mock() as router:
        route = router.post(URL).mock(side_effect=[reply(SAMPLE[s.code]) for s in REGISTRY.all()])
        code, output = run_probe(["--yes"], make_client())
    assert code == 0
    assert route.call_count == 11
    assert output.count("[PASS]") == 11
    assert "SarvamSupport.VERIFIED" in output
    assert FAKE not in output
    sent = json.loads(route.calls[0].request.content)
    assert sent["model"] == "sarvam-105b" and sent["reasoning_effort"] == "none"
    assert sent["max_tokens"] == probe.MAX_TOKENS_PER_CALL


def test_probe_fails_a_language_answered_in_english():
    with respx.mock() as router:
        router.post(URL).mock(return_value=reply("The sea is calm."))
        code, output = run_probe(["--yes", "--language", "hi"], make_client())
    assert code == 1
    assert "[FAIL] Hindi (hi)" in output
    assert "SarvamSupport.VERIFIED" not in output


def test_probe_selects_languages_and_rejects_unknown_codes():
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=reply(SAMPLE["te"]))
        code, _ = run_probe(["--yes", "--language", "te"], make_client())
    assert code == 0 and route.call_count == 1
    code, output = run_probe(["--yes", "--language", "zz"], make_client())
    assert code == 2 and "Unknown language" in output


def test_probe_missing_key_and_declined_prompt_send_nothing(monkeypatch):
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        code, _ = run_probe(["--yes"], settings=Settings(sarvam_api_key=None))
        assert code == 2
        monkeypatch.setattr("builtins.input", lambda prompt="": "no")
        code, output = run_probe([], make_client())
    assert code == 2 and route.call_count == 0 and "Nothing was sent" in output


def test_probe_token_budget_skips_remaining_languages():
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=reply(SAMPLE["hi"], tokens=probe.MAX_TOTAL_TOKENS))
        code, output = run_probe(["--yes", "--language", "hi", "--language", "hi"], make_client())
    assert route.call_count == 1
    assert code == 1 and "[SKIP]" in output
