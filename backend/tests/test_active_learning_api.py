"""Phase 5 API: options, transcription, outline, analogy, recall, retry, revisions, isolation, limits.

No network: respx intercepts every Sarvam call, and the app uses clients with a fake key.
Model replies are hand-written mocks that quote the real curated passage.
"""

import json
import logging
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import respx

from app.ai.sarvam import CallRateLimiter, RetryPolicy, SarvamChatClient, SarvamDictateClient
from app.config import SecretStr, Settings
from app.content import load_questions
from conftest import ORIGIN, register

FAKE = "test-key-do-not-use"
CHAT = "https://api.sarvam.ai/v2/chat/completions"
DICTATE = "https://api.sarvam.ai/v2/dictate"
EN_ID = "en-aesop-lion-and-mouse"
T0 = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)

KEY_IDEAS = {
    "central": {"text": "A kindness is never wasted, even the weak can help the strong.", "quote": "A kindness is never wasted"},
    "supporting": [
        {"text": "The Lion spares the Mouse although he doubts her promise.", "quote": "But he was generous and finally let the Mouse go"},
    ],
    "evidence": [{"text": "The Mouse frees the Lion from the net.", "quote": "she gnawed it until it parted"}],
    "concepts": [
        {"text": "Repaying a kindness", "quote": "some day I will surely repay you"},
        {"text": "The weak helping the strong", "quote": "even a Mouse can help a Lion"},
    ],
}
OUTLINE = "Main idea: a kindness is never wasted. The lion let the mouse go. Later the mouse gnawed the rope and freed him."


def chat_reply(body, finish="stop"):
    text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
    return httpx.Response(
        200,
        json={
            "id": "c1",
            "choices": [{"finish_reason": finish, "index": 0, "message": {"content": text, "role": "assistant"}}],
            "created": 1,
            "model": "sarvam-105b",
            "object": "chat.completion",
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        },
    )


def outline_eval(n_refs=3, level="strong", **extra):
    body = {
        "overall": {"level": level, "summary": "You captured the moral and the two key events."},
        "coverage": [{"ref": f"r{i + 1}", "status": "covered", "note": "Present."} for i in range(n_refs)],
        "strengths": [{"point": "You used the rescue as evidence.", "quote": "she gnawed it until it parted"}],
        "suggestions": ["Explain why the Lion was amused by the promise."],
        "structure": {"missing_connections": ["Link the promise to the rescue."]},
    }
    body.update(extra)
    return body


def dictate_reply(text="the lion let the mouse go", degraded=None):
    return httpx.Response(
        200,
        json={
            "request_id": "d1",
            "model": "dictate-v1-2026-11-04",
            "transcript": text,
            "text": text,
            "language_code": "en-IN",
            "corrections": [],
            "degraded": degraded,
            "usage": {"audio_duration_s": 4.0, "words": 6, "llm_input_tokens": None, "llm_output_tokens": None},
        },
    )


@pytest.fixture
def clock(app):
    now = [T0]
    app.state.clock = lambda: now[0]

    def advance(**kwargs):
        now[0] = now[0] + timedelta(**kwargs)

    return advance


@pytest.fixture
def ai(app):
    """Clients with a fake key and no retries. Every request must be intercepted by respx."""
    settings = Settings(sarvam_api_key=SecretStr(FAKE))
    app.state.chat_client = SarvamChatClient(
        settings=settings, retry=RetryPolicy(max_attempts=1), limiter=CallRateLimiter(1000, 1.0), sleep=lambda s: None
    )
    app.state.dictate_client = SarvamDictateClient(
        settings=settings, retry=RetryPolicy(max_attempts=1), limiter=CallRateLimiter(1000, 1.0), sleep=lambda s: None
    )
    return app


def finished_session(client, clock, passage_id=EN_ID):
    row = client.post("/api/reading-sessions", json={"passage_id": passage_id, "mode": "paragraph"}).json()
    clock(minutes=2)
    assert client.post(f"/api/reading-sessions/{row['id']}/finish", json={"active_ms": 100_000}).status_code == 200
    return row["id"]


def reviewed_question(passage_id=EN_ID):
    q = next(q for q in load_questions() if q.passage_id == passage_id and q.review_status == "reviewed")
    return q


def options(client, sid, router=None):
    return client.get(f"/api/reading-sessions/{sid}/activities/options")


def ready(client, clock, router):
    """A signed-in user with a finished reading and key ideas already drafted."""
    register(client)
    sid = finished_session(client, clock)
    router.post(CHAT).mock(return_value=chat_reply(KEY_IDEAS))
    assert options(client, sid).status_code == 200
    return sid


# ---- options -------------------------------------------------------------------------------


def test_options_require_sign_in_and_a_finished_own_session(client, make_client, clock, ai):
    assert client.get("/api/reading-sessions/x/activities/options").status_code == 401
    register(client)
    row = client.post("/api/reading-sessions", json={"passage_id": EN_ID, "mode": "paragraph"}).json()
    r = options(client, row["id"])
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "session_not_finished"
    assert r.json()["detail"]

    other = make_client()
    register(other, email="b@example.com")
    assert options(other, row["id"]).status_code == 404


def test_options_draft_key_ideas_once_and_hide_outline_ideas(client, clock, ai):
    register(client)
    sid = finished_session(client, clock)
    with respx.mock() as router:
        route = router.post(CHAT).mock(return_value=chat_reply(KEY_IDEAS))
        first = options(client, sid).json()
        second = options(client, sid).json()
    assert route.call_count == 1
    assert first == second
    assert first["outline_available"] is True
    assert first["key_ideas_review_status"] == "UNREVIEWED"
    assert [c["text"] for c in first["concepts"]] == ["Repaying a kindness", "The weak helping the strong"]
    dumped = json.dumps(first)
    assert "never wasted" not in dumped  # central idea is not revealed before the outline
    assert first["recall_questions"] and "options" not in first["recall_questions"][0]
    assert first["voice_available"] is True and first["voice_language_code"] == "en-IN"
    sent = json.loads(route.calls[0].request.content)
    assert "A kindness is never wasted" not in sent["messages"][0]["content"]  # passage only in the data part
    assert "A kindness is never wasted" in sent["messages"][1]["content"]


def test_options_without_a_key_still_offer_recall(client, clock):
    register(client)
    sid = finished_session(client, clock)
    with respx.mock(assert_all_called=False) as router:
        route = router.route()
        body = options(client, sid).json()
    assert route.call_count == 0
    assert body["key_ideas_error"] == "ai_not_configured"
    assert body["outline_available"] is False
    assert body["recall_questions"]


def test_ungrounded_key_ideas_are_not_stored(client, clock, ai):
    register(client)
    sid = finished_session(client, clock)
    bad = dict(KEY_IDEAS, central={"text": "Invented.", "quote": "the lion became king of the sea"})
    with respx.mock() as router:
        router.post(CHAT).mock(side_effect=[chat_reply(bad), chat_reply(KEY_IDEAS)])
        assert options(client, sid).json()["key_ideas_error"] == "key_ideas_unavailable"
        assert options(client, sid).json()["outline_available"] is True


# ---- outline -------------------------------------------------------------------------------


def test_outline_end_to_end_keeps_original_text_and_maps_references(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        route = router.post(CHAT).mock(return_value=chat_reply(outline_eval()))
        r = client.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE})
    assert r.status_code == 201
    body = r.json()
    assert body["response_text"] == OUTLINE
    assert body["evaluation_status"] == "ok"
    ev = body["evaluation"]
    assert ev["overall"]["level"] == "strong"
    assert [c["reference_id"] for c in ev["coverage"]] == [f"{EN_ID}-k1", f"{EN_ID}-k2", f"{EN_ID}-k3"]
    assert ev["structure"]["missing_connections"]
    assert "score" not in json.dumps(ev)
    sent = json.loads(route.calls[-1].request.content)["messages"][1]["content"]
    assert OUTLINE in sent and "r1 [central]" in sent and "Repaying a kindness" not in sent


def test_failed_evaluation_keeps_the_answer_and_can_be_retried(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        router.post(CHAT).mock(return_value=httpx.Response(503, json={"error": {"code": "model_overloaded"}}))
        r = client.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE})
        assert r.status_code == 201
        failed = r.json()
        assert failed["evaluation_status"] == "failed"
        assert failed["evaluation_error"] == "evaluation_unavailable"
        assert "saved" in failed["evaluation_message"]
        assert failed["response_text"] == OUTLINE

        router.post(CHAT).mock(return_value=chat_reply("this is not json"))
        again = client.post(f"/api/activities/{failed['id']}/evaluate").json()
        assert again["evaluation_error"] == "evaluation_invalid"

        router.post(CHAT).mock(return_value=chat_reply(outline_eval()))
        ok = client.post(f"/api/activities/{failed['id']}/evaluate").json()
    assert ok["evaluation_status"] == "ok" and ok["response_text"] == OUTLINE and ok["id"] == failed["id"]
    assert client.post(f"/api/activities/{failed['id']}/evaluate").status_code == 409
    stats = ai.state.evaluation_stats.snapshot()["outline:en"]
    assert stats["successes"] == 1 and stats["failure_reasons"] == {"evaluation_unavailable": 1, "evaluation_invalid": 1}


def test_revision_is_a_new_attempt_and_the_original_stays(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        router.post(CHAT).mock(return_value=chat_reply(outline_eval()))
        first = client.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE}).json()
        clock(seconds=5)
        revised_text = OUTLINE + " The lion laughed at the promise."
        second = client.post(
            f"/api/reading-sessions/{sid}/activities",
            json={"kind": "outline", "text": revised_text, "revision_of": first["id"]},
        ).json()
    assert second["id"] != first["id"] and second["revision_of"] == first["id"]
    history = client.get(f"/api/reading-sessions/{sid}/activities").json()
    assert [h["id"] for h in history] == [second["id"], first["id"]]
    assert history[1]["response_text"] == OUTLINE


def test_revision_must_match_kind_and_session(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        router.post(CHAT).mock(return_value=chat_reply(outline_eval()))
        first = client.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE}).json()
    r = client.post(
        f"/api/reading-sessions/{sid}/activities",
        json={"kind": "analogy", "text": "like a seed", "concept_text": "kindness", "revision_of": first["id"]},
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "revision_not_found"


# ---- analogy -------------------------------------------------------------------------------

ANALOGY = "Repaying kindness is like a seed you plant today that feeds you in a hard season."


def analogy_eval(holds=(True, True)):
    parts = ["a seed you plant today", "feeds you in a hard season"]
    return {
        "overall": {"level": "strong", "summary": "The analogy captures help that returns later."},
        "coverage": [],
        "suggestions": ["Say who plants the seed in the story."],
        "analogy": {
            "mapping": [
                {"reader_part": p, "passage_part": "the Lion sparing the Mouse", "relation_holds": h, "note": ""}
                for p, h in zip(parts, holds)
            ],
            "breaks_down_at": ["A seed does not choose to repay."],
        },
    }


def test_analogy_with_model_concept_and_with_the_readers_own_concept(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        concept = options(client, sid).json()["concepts"][0]
        route = router.post(CHAT).mock(return_value=chat_reply(analogy_eval()))
        picked = client.post(
            f"/api/reading-sessions/{sid}/activities",
            json={"kind": "analogy", "text": ANALOGY, "concept_id": concept["id"]},
        ).json()
        own = client.post(
            f"/api/reading-sessions/{sid}/activities",
            json={"kind": "analogy", "text": ANALOGY, "concept_text": "Mercy from the powerful"},
        ).json()
    assert picked["evaluation_status"] == "ok" and picked["concept_text"] == "Repaying a kindness"
    assert own["concept_text"] == "Mercy from the powerful" and own["concept_id"] is None
    assert "<concept>\nMercy from the powerful" in json.loads(route.calls[-1].request.content)["messages"][1]["content"]
    assert picked["evaluation"]["analogy"]["breaks_down_at"]


def test_analogy_with_broken_relations_is_capped(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        router.post(CHAT).mock(return_value=chat_reply(analogy_eval(holds=(False, False))))
        body = client.post(
            f"/api/reading-sessions/{sid}/activities",
            json={"kind": "analogy", "text": ANALOGY, "concept_text": "Repaying a kindness"},
        ).json()
    assert body["evaluation"]["overall"]["level"] == "weak"
    assert body["evaluation"]["checks"]["adjustments"]


@pytest.mark.parametrize(
    "payload",
    [
        {"kind": "analogy", "text": ANALOGY},
        {"kind": "analogy", "text": ANALOGY, "concept_id": "x", "concept_text": "y"},
        {"kind": "outline", "text": OUTLINE, "concept_text": "y"},
        {"kind": "recall", "text": "rice"},
        {"kind": "outline", "text": "   "},
        {"kind": "outline", "text": "x" * 4001},
        {"kind": "outline", "text": OUTLINE, "raw_transcript": "um"},
        {"kind": "outline", "text": OUTLINE, "extra": 1},
    ],
)
def test_invalid_submissions_are_rejected_and_nothing_is_saved(client, clock, ai, payload):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        r = client.post(f"/api/reading-sessions/{sid}/activities", json=payload)
    assert r.status_code == 422
    assert client.get(f"/api/reading-sessions/{sid}/activities").json() == []


def test_concept_from_another_passage_is_rejected(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        r = client.post(
            f"/api/reading-sessions/{sid}/activities",
            json={"kind": "analogy", "text": ANALOGY, "concept_id": "ta-other-k4"},
        )
    assert r.json()["error"]["code"] == "concept_not_found"


# ---- recall --------------------------------------------------------------------------------


def test_recall_uses_the_correct_option_and_does_not_touch_the_quiz(client, clock, ai):
    q = reviewed_question()
    expected = q.options[q.answer_index]
    answer = f"I think it was {expected}."
    body = {
        "overall": {"level": "adequate", "summary": "You named the right idea."},
        "coverage": [{"ref": "r1", "status": "covered", "note": "Matches the passage."}],
        "suggestions": ["Add a detail from the passage."],
    }
    with respx.mock() as router:
        sid = ready(client, clock, router)
        route = router.post(CHAT).mock(return_value=chat_reply(body))
        r = client.post(
            f"/api/reading-sessions/{sid}/activities", json={"kind": "recall", "text": answer, "question_id": q.id}
        )
    assert r.status_code == 201 and r.json()["evaluation_status"] == "ok"
    sent = json.loads(route.calls[-1].request.content)["messages"][1]["content"]
    assert expected in sent and q.prompt in sent
    assert r.json()["evaluation"]["coverage"][0]["reference_id"] == q.id

    # The multiple-choice quiz for this session is still open and scored as before.
    questions = client.get(f"/api/passages/{EN_ID}/questions").json()
    keys = {x.id: x.answer_index for x in load_questions() if x.passage_id == EN_ID}
    quiz = client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": {x["id"]: keys[x["id"]] for x in questions}})
    assert quiz.status_code == 201 and quiz.json()["accuracy"] == 1.0
    assert client.get("/api/baselines").json() == []


def test_recall_question_must_belong_to_the_passage(client, clock, ai):
    other = next(q for q in load_questions() if q.passage_id != EN_ID)
    with respx.mock() as router:
        sid = ready(client, clock, router)
        r = client.post(
            f"/api/reading-sessions/{sid}/activities", json={"kind": "recall", "text": "x y z", "question_id": other.id}
        )
    assert r.json()["error"]["code"] == "question_not_found"


def test_recall_in_tamil_asks_for_tamil_feedback(client, clock, ai):
    register(client)
    ta_id = next(p["id"] for p in client.get("/api/passages", params={"language": "ta"}).json())
    sid = finished_session(client, clock, ta_id)
    q = reviewed_question(ta_id)
    text = client.get(f"/api/passages/{ta_id}").json()["text"]
    quote = text.split()[0] + " " + text.split()[1]
    body = {
        "overall": {"level": "adequate", "summary": "உங்கள் பதில் பெரும்பாலும் சரி."},
        "coverage": [{"ref": "r1", "status": "partial", "note": "இன்னும் விவரம் தேவை."}],
        "strengths": [{"point": "பத்தியின் தொடக்கத்தைச் சரியாகச் சொன்னீர்கள்.", "quote": quote}],
        "suggestions": ["பத்தியிலிருந்து ஒரு விவரம் சேர்க்கவும்."],
    }
    with respx.mock() as router:
        route = router.post(CHAT).mock(return_value=chat_reply(body))
        r = client.post(
            f"/api/reading-sessions/{sid}/activities",
            json={"kind": "recall", "text": q.options[q.answer_index], "question_id": q.id},
        )
    assert r.json()["evaluation_status"] == "ok", r.json()
    assert r.json()["language"] == "ta"
    assert "Tamil" in json.loads(route.calls[0].request.content)["messages"][0]["content"]


# ---- voice ---------------------------------------------------------------------------------


def test_transcribe_returns_editable_text_stores_nothing_and_uses_passage_language(client, clock, ai):
    register(client)
    ta_id = next(p["id"] for p in client.get("/api/passages", params={"language": "ta"}).json())
    sid = finished_session(client, clock, ta_id)
    with respx.mock() as router:
        route = router.post(DICTATE).mock(return_value=dictate_reply("நெல்"))
        r = client.post(
            f"/api/reading-sessions/{sid}/transcribe",
            content=b"webm-bytes",
            headers={"Content-Type": "audio/webm;codecs=opus"},
        )
    assert r.status_code == 200
    assert r.json() == {"text": "நெல்", "transcript": "நெல்", "degraded": None, "language": "ta", "audio_seconds": 4.0}
    assert b"ta-IN" in route.calls[0].request.content
    assert client.get(f"/api/reading-sessions/{sid}/activities").json() == []


@pytest.mark.parametrize(
    ("content", "content_type", "status", "code"),
    [
        (b"x", "text/plain", 415, "audio_type_unsupported"),
        (b"", "audio/webm", 422, "audio_empty"),
        (b"x" * 5_000_001, "audio/webm", 413, "audio_too_large"),
    ],
)
def test_transcribe_rejects_bad_audio_without_calling_sarvam(client, clock, ai, content, content_type, status, code):
    register(client)
    sid = finished_session(client, clock)
    with respx.mock(assert_all_called=False) as router:
        route = router.route()
        r = client.post(f"/api/reading-sessions/{sid}/transcribe", content=content, headers={"Content-Type": content_type})
    assert (r.status_code, r.json()["error"]["code"]) == (status, code)
    assert route.call_count == 0


@pytest.mark.parametrize(
    ("response", "status", "code"),
    [
        (httpx.Response(503, json={"error": {"code": "model_overloaded"}}), 502, "transcription_failed"),
        (httpx.Response(429, json={"error": {"code": "rate_limit_exceeded_error"}}, headers={"Retry-After": "7"}), 429, "rate_limited"),
        (httpx.Response(403, json={"error": {"code": "invalid_api_key_error", "message": "secret detail"}}), 502, "transcription_failed"),
    ],
)
def test_transcription_errors_are_structured(client, clock, ai, response, status, code):
    register(client)
    sid = finished_session(client, clock)
    with respx.mock() as router:
        router.post(DICTATE).mock(return_value=response)
        r = client.post(f"/api/reading-sessions/{sid}/transcribe", content=b"a", headers={"Content-Type": "audio/webm"})
    assert (r.status_code, r.json()["error"]["code"]) == (status, code)
    assert "secret detail" not in r.text and FAKE not in r.text
    if status == 429:
        assert r.headers["Retry-After"] == "7"


def test_transcribe_without_a_key_tells_the_reader_to_type(client, clock):
    register(client)
    sid = finished_session(client, clock)
    with respx.mock(assert_all_called=False) as router:
        route = router.route()
        r = client.post(f"/api/reading-sessions/{sid}/transcribe", content=b"a", headers={"Content-Type": "audio/webm"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "ai_not_configured"
    assert route.call_count == 0


def test_voice_answer_is_saved_with_its_raw_transcript(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        router.post(CHAT).mock(return_value=chat_reply(outline_eval()))
        r = client.post(
            f"/api/reading-sessions/{sid}/activities",
            json={"kind": "outline", "text": OUTLINE, "input_method": "voice", "raw_transcript": "um " + OUTLINE,
                  "dictate_degraded": "llm_timeout"},
        )
    body = r.json()
    assert body["input_method"] == "voice" and body["raw_transcript"].startswith("um ")
    assert body["dictate_degraded"] == "llm_timeout" and body["response_text"] == OUTLINE


# ---- security ------------------------------------------------------------------------------


def test_state_changing_routes_need_an_allowed_origin(client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
    for path, kwargs in [
        (f"/api/reading-sessions/{sid}/activities", {"json": {"kind": "outline", "text": OUTLINE}}),
        (f"/api/reading-sessions/{sid}/transcribe", {"content": b"a", "headers": {"Content-Type": "audio/webm"}}),
        ("/api/activities/x/evaluate", {}),
    ]:
        headers = {**kwargs.pop("headers", {}), "Origin": "https://evil.example"}
        assert client.post(path, headers=headers, **kwargs).status_code == 403


def test_users_cannot_see_or_retry_each_others_attempts(client, make_client, clock, ai):
    with respx.mock() as router:
        sid = ready(client, clock, router)
        router.post(CHAT).mock(return_value=httpx.Response(503, json={}))
        attempt = client.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE}).json()
    other = make_client()
    register(other, email="b@example.com")
    assert other.get(f"/api/reading-sessions/{sid}/activities").status_code == 404
    assert other.post(f"/api/activities/{attempt['id']}/evaluate").status_code == 404
    assert other.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE}).status_code == 404


def test_evaluation_rate_limit_rejects_before_saving(client, clock, ai):
    ai.state.limiter_evaluate.limit = 1
    with respx.mock() as router:
        sid = ready(client, clock, router)  # drafting key ideas used the one allowed call
        r = client.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"
    assert client.get(f"/api/reading-sessions/{sid}/activities").json() == []


def test_logs_hold_no_reader_text_passage_or_key(client, clock, ai, caplog):
    with caplog.at_level(logging.DEBUG):
        with respx.mock() as router:
            sid = ready(client, clock, router)
            router.post(CHAT).mock(
                side_effect=[httpx.Response(503, json={"error": {"code": "x"}}), chat_reply(outline_eval())]
            )
            attempt = client.post(f"/api/reading-sessions/{sid}/activities", json={"kind": "outline", "text": OUTLINE}).json()
            client.post(f"/api/activities/{attempt['id']}/evaluate")
    assert OUTLINE not in caplog.text and "gnawed" not in caplog.text and FAKE not in caplog.text
