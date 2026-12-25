from datetime import datetime, timedelta, timezone

import pytest

from app import quiz as rules
from app.content import load_passages, load_questions
from conftest import register

T0 = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)


# --- rules (ADR-005) ----------------------------------------------------------------------

KEYS = [rules.QuestionKey("q1", 1, 4), rules.QuestionKey("q2", 0, 4)]


def test_score_and_accuracy():
    reviews = rules.score(KEYS, {"q1": 1, "q2": 3})
    assert [r.correct for r in reviews] == [True, False]
    assert rules.accuracy(reviews) == 0.5


@pytest.mark.parametrize("answers", [{"q1": 1}, {"q1": 1, "q2": 0, "q3": 0}, {"q1": 4, "q2": 0}, {"q1": -1, "q2": 0}])
def test_score_rejects_bad_answers(answers):
    with pytest.raises(rules.AnswerError):
        rules.score(KEYS, answers)


def test_effective_wpm_and_change():
    assert rules.effective_wpm(240, 0.75) == 180.0
    assert rules.effective_wpm(200, 0) == 0.0
    assert rules.change_percent(110, 100) == 10.0
    assert rules.change_percent(90, 100) == -10.0
    assert rules.change_percent(50, 0) is None


def result(pid, wpm, acc, minutes):
    return rules.CalibrationResult(pid, wpm, acc, rules.effective_wpm(wpm, acc), T0 + timedelta(minutes=minutes))


def test_baseline_needs_three_distinct_passages():
    assert rules.compute_baseline([result("a", 200, 1, 0), result("a", 300, 1, 1), result("b", 250, 1, 2)]) is None


def test_baseline_uses_median_and_mean():
    b = rules.compute_baseline([result("a", 200, 1.0, 0), result("b", 300, 0.5, 1), result("c", 250, 0.75, 2)])
    assert b.wpm == 250.0
    assert b.accuracy == 0.75
    assert b.effective_wpm == 187.5  # median of 200, 150, 187.5
    assert b.passages_used == 3


def test_baseline_uses_newest_result_per_passage_and_three_most_recent():
    results = [
        result("a", 100, 1, 0),
        result("b", 200, 1, 1),
        result("c", 300, 1, 2),
        result("a", 400, 1, 3),  # replaces the first "a"
        result("d", 500, 1, 4),  # pushes out "b", the oldest
    ]
    b = rules.compute_baseline(results)
    assert b.wpm == 400.0  # median of 300, 400, 500


# --- content ------------------------------------------------------------------------------


def test_questions_file_is_valid():
    passages = load_passages()
    questions = load_questions(passage_ids={p.id for p in passages})
    for p in passages:
        own = [q for q in questions if q.passage_id == p.id]
        assert len(own) >= 4, p.id
        assert len({q.answer_index for q in own}) > 1, f"{p.id}: answers all in the same position"
    # All curated content was reviewed for v1.0. New unreviewed content must say so explicitly.
    assert all(q.review_status in {"reviewed", "draft", "UNREVIEWED"} for q in questions)
    for lang in ("en", "ta"):
        assert sum(p.language == lang for p in passages) >= rules.CALIBRATION_PASSAGES


def test_questions_must_refer_to_known_passages(tmp_path):
    path = tmp_path / "q.json"
    path.write_text(
        '{"questions": [{"id": "x-q1", "passage_id": "nope", "prompt": "?", "options": ["a", "b"],'
        ' "answer_index": 0, "review_status": "draft"}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_questions(path, passage_ids={"other"})


def test_question_answer_index_must_be_an_option(tmp_path):
    path = tmp_path / "q.json"
    path.write_text(
        '{"questions": [{"id": "x-q1", "passage_id": "p", "prompt": "?", "options": ["a", "b"],'
        ' "answer_index": 2, "review_status": "draft"}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_questions(path)


# --- API ----------------------------------------------------------------------------------


@pytest.fixture
def clock(app):
    now = [T0]
    app.state.clock = lambda: now[0]

    def advance(**kwargs):
        now[0] = now[0] + timedelta(**kwargs)

    return advance


def passages(client, language="en"):
    return client.get("/api/passages", params={"language": language}).json()


def read(client, clock, passage, mode="paragraph", purpose="practice", active_ms=60_000):
    r = client.post("/api/reading-sessions", json={"passage_id": passage["id"], "mode": mode, "purpose": purpose})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    clock(minutes=2)
    body = {"active_ms": active_ms}
    if mode == "rsvp":
        body["words_read"] = passage["word_count"]
    assert client.post(f"/api/reading-sessions/{sid}/finish", json=body).status_code == 200
    return sid


def answers_for(client, passage_id, correct=None):
    """All right answers, or exactly `correct` right answers. Uses the content file as the key."""
    key = {q.id: q.answer_index for q in load_questions() if q.passage_id == passage_id}
    shown = client.get(f"/api/passages/{passage_id}/questions").json()
    out = {}
    for i, q in enumerate(shown):
        right = key[q["id"]]
        out[q["id"]] = right if correct is None or i < correct else (right + 1) % len(q["options"])
    return out


def test_questions_endpoint_hides_answers(client):
    register(client)
    p = passages(client)[0]
    qs = client.get(f"/api/passages/{p['id']}/questions").json()
    assert len(qs) == 4
    assert all(set(q) == {"id", "prompt", "options", "review_status"} for q in qs)
    assert client.get("/api/passages/nope/questions").status_code == 404


def test_quiz_scores_and_reveals_answers(client, clock):
    register(client)
    p = passages(client)[0]
    sid = read(client, clock, p)
    r = client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers_for(client, p["id"], correct=3)})
    assert r.status_code == 201, r.text
    body = r.json()
    assert (body["correct"], body["total"], body["accuracy"]) == (3, 4, 0.75)
    assert body["wpm"] == p["word_count"]
    assert body["effective_wpm"] == round(p["word_count"] * 0.75, 1)
    assert len(body["review"]) == 4 and sum(x["correct"] for x in body["review"]) == 3
    assert body["baseline"] is None and body["change_vs_baseline_percent"] is None


def test_quiz_needs_finished_reading_and_only_once(client, clock):
    register(client)
    p = passages(client)[0]
    sid = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "paragraph"}).json()["id"]
    answers = answers_for(client, p["id"])
    assert client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers}).status_code == 409
    clock(minutes=1)
    client.post(f"/api/reading-sessions/{sid}/finish", json={"active_ms": 30_000})
    assert client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers}).status_code == 201
    assert client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers}).status_code == 409


def test_quiz_rejects_incomplete_or_invalid_answers(client, clock):
    register(client)
    p = passages(client)[0]
    sid = read(client, clock, p)
    answers = answers_for(client, p["id"])
    first = next(iter(answers))
    url = f"/api/reading-sessions/{sid}/quiz"
    assert client.post(url, json={"answers": {first: answers[first]}}).status_code == 422
    assert client.post(url, json={"answers": {**answers, "other-q": 0}}).status_code == 422
    assert client.post(url, json={"answers": {**answers, first: 9}}).status_code == 422
    assert client.post(url, json={"answers": {}}).status_code == 422
    assert client.post(url, json={"answers": answers}).status_code == 201  # earlier failures saved nothing


def test_quiz_is_per_user_and_needs_allowed_origin(make_client, clock):
    a, b = make_client(), make_client()
    register(a, "a@example.com")
    register(b, "b@example.com")
    p = passages(a)[0]
    sid = read(a, clock, p)
    answers = answers_for(a, p["id"])
    assert b.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers}).status_code == 404
    bad = a.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers}, headers={"Origin": "https://evil.example"})
    assert bad.status_code == 403


def test_calibration_requires_paragraph_mode(client):
    register(client)
    p = passages(client)[0]
    r = client.post("/api/reading-sessions", json={"passage_id": p["id"], "mode": "rsvp", "purpose": "calibration"})
    assert r.status_code == 422


def test_calibration_sets_baseline_after_three_passages(client, clock):
    register(client)
    en = passages(client, "en")
    progress = client.get("/api/calibration/en").json()
    assert (progress["done"], progress["needed"], progress["baseline"]) == (0, 3, None)
    assert progress["next_passage_id"] in {p["id"] for p in en}

    by_id = {p["id"]: p for p in en}
    for i in range(3):
        pid = client.get("/api/calibration/en").json()["next_passage_id"]
        sid = read(client, clock, by_id[pid], purpose="calibration")
        body = client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers_for(client, pid)}).json()
        assert body["calibration"]["done"] == i + 1
        assert (body["calibration"]["baseline"] is None) == (i < 2)
        clock(minutes=5)

    baseline = client.get("/api/baselines").json()
    assert len(baseline) == 1 and baseline[0]["language"] == "en"
    assert baseline[0]["accuracy"] == 1.0 and baseline[0]["passages_used"] == 3
    assert client.get("/api/calibration/ta").json()["baseline"] is None  # per language


def calibrate(client, clock, language="en", active_ms=60_000):
    by_id = {p["id"]: p for p in passages(client, language)}
    for _ in range(3):
        pid = client.get(f"/api/calibration/{language}").json()["next_passage_id"]
        sid = read(client, clock, by_id[pid], purpose="calibration", active_ms=active_ms)
        client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers_for(client, pid)})
        clock(minutes=5)


def test_practice_paragraph_is_compared_with_baseline(client, clock):
    register(client)
    calibrate(client, clock)
    base = client.get("/api/baselines").json()[0]["effective_wpm"]
    p = passages(client)[0]
    sid = read(client, clock, p, active_ms=30_000)  # twice as fast
    body = client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers_for(client, p["id"])}).json()
    assert body["baseline"]["effective_wpm"] == base
    assert body["change_vs_baseline_percent"] == rules.change_percent(body["effective_wpm"], base)
    assert body["calibration"] is None


def test_rsvp_practice_is_not_compared(client, clock):
    register(client)
    calibrate(client, clock)
    p = passages(client)[0]
    sid = read(client, clock, p, mode="rsvp")
    body = client.post(f"/api/reading-sessions/{sid}/quiz", json={"answers": answers_for(client, p["id"])}).json()
    assert body["baseline"] is not None and body["change_vs_baseline_percent"] is None


def test_baselines_are_isolated_between_users(make_client, clock):
    a, b = make_client(), make_client()
    register(a, "a@example.com")
    register(b, "b@example.com")
    calibrate(a, clock)
    assert len(a.get("/api/baselines").json()) == 1
    assert b.get("/api/baselines").json() == []
    assert b.get("/api/calibration/en").json()["done"] == 0


def test_tamil_calibration(client, clock):
    register(client)
    calibrate(client, clock, "ta")
    assert [b["language"] for b in client.get("/api/baselines").json()] == ["ta"]
    assert client.get("/api/calibration/fr").status_code == 422
