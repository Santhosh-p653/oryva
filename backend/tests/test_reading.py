import unicodedata
from datetime import datetime, timedelta, timezone

import pytest

from app.content import load_passages
from app.text_metrics import normalize, tamil_letter_count, word_count, words, words_per_minute
from conftest import ORIGIN, register

T0 = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)


# --- ADR-002 word counting ----------------------------------------------------------------


def test_english_words_exclude_standalone_punctuation_and_keep_hyphenated():
    assert words("Hello, world - tip-toes! --") == ["Hello,", "world", "tip-toes!"]
    assert word_count("  \n ") == 0


def test_numbers_count_as_words():
    assert word_count("In 1919 there were 3 fables.") == 6


def test_nfc_normalization():
    decomposed = unicodedata.normalize("NFD", "café")
    assert normalize(decomposed) == "café"
    assert word_count(decomposed + " au lait") == 3


def test_tamil_words_and_letters():
    text = "கல்வி கற்க"
    assert word_count(text) == 2
    # க ல் வி | க ற் க  -> 6 letters
    assert tamil_letter_count(text) == 6
    assert tamil_letter_count("ஃ") == 1


def test_zero_width_characters_are_removed():
    assert normalize("செல்வன்\u200c") == "செல்வன்"
    assert word_count("\u200c \u200b") == 0


def test_words_per_minute():
    assert words_per_minute(200, 60_000) == 200
    assert words_per_minute(150, 30_000) == 300
    with pytest.raises(ValueError):
        words_per_minute(10, 0)
    with pytest.raises(ValueError):
        words_per_minute(-1, 1000)


# --- curated content ------------------------------------------------------------------------


def test_content_file_is_valid():
    passages = load_passages()
    assert {p.language for p in passages} == {"en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "or"}
    for p in passages:
        if p.language in {"en", "ta"}:
            assert p.source_url.startswith("https://archive.org/")
        else:  # original text written for Oryva (content/curated/context.md)
            assert p.id.startswith(f"{p.language}-original-") and p.source_author == "Oryva"
        assert word_count(p.text) >= 50, p.id
        assert "\u200c" not in p.text
    assert all(p.review_status in {"reviewed", "UNREVIEWED"} for p in passages)


# --- reading API ----------------------------------------------------------------------------


@pytest.fixture
def clock(app):
    now = [T0]
    app.state.clock = lambda: now[0]

    def advance(**kwargs):
        now[0] = now[0] + timedelta(**kwargs)

    return advance


def first_passage(client, language="en"):
    return client.get("/api/passages", params={"language": language}).json()[0]


def test_passages_require_auth(client):
    assert client.get("/api/passages").status_code == 401


def test_list_and_detail(client):
    register(client)
    en = client.get("/api/passages", params={"language": "en"}).json()
    ta = client.get("/api/passages", params={"language": "ta"}).json()
    assert en and ta
    assert all(p["language"] == "en" for p in en)
    detail = client.get(f"/api/passages/{ta[0]['id']}").json()
    assert len(detail["words"]) == detail["word_count"]
    assert detail["letter_count"] > detail["word_count"]
    assert detail["license"] and detail["source_url"]
    assert client.get("/api/passages/nope").status_code == 404
    assert client.get("/api/passages", params={"language": "fr"}).status_code == 422


def test_paragraph_session_gives_estimated_wpm(client, clock):
    register(client)
    p = first_passage(client)
    start = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"})
    assert start.status_code == 201 and start.json()["wpm"] is None
    clock(minutes=2)
    done = client.post(f"/api/reading-sessions/{start.json()['id']}/finish", json={"active_ms": 60_000}).json()
    assert done["words_read"] == p["word_count"]
    assert done["wpm"] == round(p["word_count"], 1)
    assert done["wpm_is_estimate"] is True


def test_rsvp_session_uses_words_shown(client, clock):
    register(client)
    p = first_passage(client)
    sid = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "rsvp"}).json()["id"]
    clock(minutes=1)
    url = f"/api/reading-sessions/{sid}/finish"
    assert client.post(url, json={"active_ms": 30_000}).status_code == 422
    assert client.post(url, json={"active_ms": 30_000, "words_read": p["word_count"] + 1}).status_code == 422
    done = client.post(url, json={"active_ms": 30_000, "words_read": 100}).json()
    assert done["wpm"] == 200.0 and done["wpm_is_estimate"] is False


def test_finish_twice_conflicts(client, clock):
    register(client)
    p = first_passage(client)
    sid = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"}).json()["id"]
    clock(minutes=1)
    url = f"/api/reading-sessions/{sid}/finish"
    assert client.post(url, json={"active_ms": 30_000}).status_code == 200
    assert client.post(url, json={"active_ms": 30_000}).status_code == 409


@pytest.mark.parametrize("active_ms", [999, 0, -5, 4 * 3600 * 1000 + 1])
def test_active_time_bounds(client, clock, active_ms):
    register(client)
    p = first_passage(client)
    sid = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"}).json()["id"]
    clock(hours=5)
    assert client.post(f"/api/reading-sessions/{sid}/finish", json={"active_ms": active_ms}).status_code == 422


def test_active_time_cannot_exceed_elapsed_time(client, clock):
    register(client)
    p = first_passage(client)
    sid = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"}).json()["id"]
    clock(seconds=10)
    url = f"/api/reading-sessions/{sid}/finish"
    assert client.post(url, json={"active_ms": 60_000}).status_code == 422
    assert client.post(url, json={"active_ms": 11_000}).status_code == 200  # within 2 s tolerance


def test_unknown_passage_and_bad_mode(client):
    register(client)
    assert client.post("/api/reading-sessions", json={"passage_id": "nope", "mode": "paragraph"}).status_code == 404
    p = first_passage(client)
    assert client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "turbo"}).status_code == 422


def test_reading_requires_allowed_origin(client):
    register(client)
    p = first_passage(client)
    r = client.post(
        "/api/reading-sessions",
        json={"passage_id": p["id"], "mode": "paragraph"},
        headers={"Origin": "https://evil.example"},
    )
    assert r.status_code == 403


def test_sessions_are_isolated_between_users(make_client, clock):
    a, b = make_client(), make_client()
    register(a, "a@example.com")
    register(b, "b@example.com")
    p = first_passage(a)
    sid = a.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"}).json()["id"]
    clock(minutes=1)
    assert b.post(f"/api/reading-sessions/{sid}/finish", json={"active_ms": 30_000}).status_code == 404
    assert a.post(f"/api/reading-sessions/{sid}/finish", json={"active_ms": 30_000}).status_code == 200
    assert [s["id"] for s in a.get("/api/reading-sessions").json()] == [sid]
    assert b.get("/api/reading-sessions").json() == []


def test_history_lists_finished_sessions_newest_first(client, clock):
    register(client)
    p = first_passage(client)
    ids = []
    for _ in range(2):
        sid = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"}).json()["id"]
        clock(minutes=1)
        client.post(f"/api/reading-sessions/{sid}/finish", json={"active_ms": 30_000})
        ids.append(sid)
    client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"})  # unfinished
    assert [s["id"] for s in client.get("/api/reading-sessions").json()] == ids[::-1]
    assert ORIGIN
