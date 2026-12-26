"""All 11 languages end to end: counting per script, settings, content and baseline isolation. Offline."""

import typing

import pytest

from app.content import load_passages, load_questions, passage_values
from app.languages.dictate import DICTATE_CODES
from app.languages.registry import REGISTRY
from app.languages.validation import passage_matches_language
from app.schemas import Language
from app.text_metrics import grapheme_count, tamil_letter_count, word_count
from conftest import register
from test_api import VALID_SETTINGS
from test_quiz import calibrate, clock  # noqa: F401  (clock is a fixture)

LANGS = ["en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "or"]

# (text, words). Words split on whitespace only; a standalone danda is punctuation.
COUNTS = {
    "hi": ("क्षमा करें । नमस्ते", 3),
    "mr": ("मराठी भाषा", 2),
    "bn": ("বাংলা ভাষা", 2),
    "ta": ("தமிழ் மொழி", 2),
    "te": ("తెలుగు భాష", 2),
    "kn": ("ಕನ್ನಡ ಭಾಷೆ", 2),
    "ml": ("മലയാളം ഭാഷ", 2),
    "gu": ("ગુજરાતી ભાષા", 2),
    "pa": ("ਪੰਜਾਬੀ ਭਾਸ਼ਾ", 2),
    "or": ("ଓଡ଼ିଆ ଭାଷା", 2),
}


def test_backend_language_list_matches_registry():
    assert set(typing.get_args(Language)) == set(LANGS) == {s.code for s in REGISTRY.all()}
    assert all(s.generation_available for s in REGISTRY.all())


def test_odia_codes_differ_between_chat_and_dictate():
    assert REGISTRY.get("or").sarvam_code == "od-IN"
    assert DICTATE_CODES["or"] == "or-IN"
    assert set(LANGS) <= set(DICTATE_CODES)


@pytest.mark.parametrize("code", sorted(COUNTS))
def test_word_and_grapheme_counts_per_script(code):
    text, words = COUNTS[code]
    assert word_count(text) == words
    assert grapheme_count(text) > 0
    assert grapheme_count(text) == grapheme_count(text + " ।,.!?123")  # punctuation and digits ignored


def test_grapheme_examples():
    assert grapheme_count("क्ष") == 1  # conjunct is one cluster
    assert grapheme_count("नमस्ते") == 3  # न, म, स्ते
    assert grapheme_count("ଓଡ଼ିଆ") == 3  # ଓ, ଡ଼ି, ଆ
    assert grapheme_count("தமிழ்") == 3 == tamil_letter_count("தமிழ்")
    assert grapheme_count("a\u200cb") == 2  # zero-width characters are removed first
    assert word_count("नमस्ते । दुनिया") == 2


def test_curated_content_covers_every_language():
    passages = load_passages()
    load_questions(passage_ids={p.id for p in passages})
    for code in LANGS:
        mine = [p for p in passages if p.language == code]
        assert len(mine) >= 3, code
        for p in mine:
            assert passage_matches_language(p.text, REGISTRY.get(code)), p.id


@pytest.mark.parametrize("code", LANGS)
def test_letter_count_rule_per_language(code):
    p = next(p for p in load_passages() if p.language == code)
    lc = passage_values(p)["letter_count"]
    if code == "en":
        assert lc is None
    elif code == "ta":
        assert lc == tamil_letter_count(p.text)
    else:
        assert lc == grapheme_count(p.text) > 0


@pytest.mark.parametrize("code", LANGS)
def test_settings_accept_every_language(client, code):
    register(client)
    r = client.put("/api/settings", json={**VALID_SETTINGS, "language_preference": code})
    assert r.status_code == 200, r.text
    assert client.get("/api/settings").json()["language_preference"] == code


@pytest.mark.parametrize("bad", ["fr", "od", "hi-IN", "", "EN"])
def test_settings_reject_unknown_language(client, bad):
    register(client)
    assert client.put("/api/settings", json={**VALID_SETTINGS, "language_preference": bad}).status_code == 422


@pytest.mark.parametrize("code", ["hi", "or"])
def test_passages_and_calibration_endpoints_accept_new_languages(client, code):
    register(client)
    items = client.get("/api/passages", params={"language": code}).json()
    assert len(items) == 3 and all(p["language"] == code for p in items)
    assert client.get(f"/api/calibration/{code}").json()["next_passage_id"] in {p["id"] for p in items}


def test_baselines_are_isolated_per_language(client, clock):  # noqa: F811
    register(client)
    calibrate(client, clock, "hi", active_ms=60_000)
    calibrate(client, clock, "ml", active_ms=30_000)
    baselines = {b["language"]: b for b in client.get("/api/baselines").json()}
    assert set(baselines) == {"hi", "ml"}
    assert baselines["hi"]["wpm"] != baselines["ml"]["wpm"]
    for other in ("en", "ta", "bn", "or"):
        progress = client.get(f"/api/calibration/{other}").json()
        assert progress["done"] == 0 and progress["baseline"] is None
