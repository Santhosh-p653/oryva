"""Offline tests for the stateless Document AI parse and Transliterate clients and routes.

Every Sarvam SDK object is a fake. No network call leaves the process and the key is a fake.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.ai.sarvam import (
    CallRateLimiter,
    RetryPolicy,
    SarvamDocAIClient,
    SarvamResponseError,
    SarvamTransientError,
    SarvamTransliterateClient,
)
from app.config import SecretStr, Settings
from conftest import register

FAKE = Settings(sarvam_api_key=SecretStr("test-key-do-not-use"))
NO_RETRY = RetryPolicy(max_attempts=1)
FAST = CallRateLimiter(1000, 1.0)


class FakeTranslitSDK:
    def __init__(self, output="vanakkam", request_id="req-1"):
        self.calls = []
        self._output = output
        self._request_id = request_id
        self.text = SimpleNamespace(transliterate=self._transliterate)

    def _transliterate(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(transliterated_text=self._output, request_id=self._request_id,
                               source_language_code=kwargs["source_language_code"])


class FakeDocAISDK:
    def __init__(self, statuses=("pending", "completed"), text_blocks=("வணக்கம்", "உலகம்"), pages=2):
        self.statuses = list(statuses)
        self.calls = []
        self._blocks = text_blocks
        self._pages = pages
        self.doc_ai = SimpleNamespace(
            parse=self._parse,
            get_status=self._get_status,
            get_results=self._get_results,
        )

    def _parse(self, **kwargs):
        self.calls.append(("parse", kwargs))
        return SimpleNamespace(job_id="job-123", status="pending", run_id="run-1")

    def _get_status(self, job_id, **kwargs):
        self.calls.append(("status", job_id))
        state = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return SimpleNamespace(job_id=job_id, status=state)

    def _get_results(self, job_id, **kwargs):
        self.calls.append(("results", job_id))
        blocks = [
            SimpleNamespace(text=t, reading_order=i)
            for i, t in enumerate(self._blocks)
        ]
        page = SimpleNamespace(page_num=1, blocks=blocks)
        doc = SimpleNamespace(page_count=self._pages, pages=[page])
        usage = SimpleNamespace(pages_processed=self._pages, pages_succeeded=self._pages, pages_total=self._pages)
        return SimpleNamespace(job_id=job_id, status="completed", usage=usage, documents=[doc])


# --- client unit tests -------------------------------------------------------------------------


def test_transliterate_client_calls_sdk_and_emits_usage():
    events = []
    sdk = FakeTranslitSDK(output="vanakkam")
    client = SarvamTransliterateClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=sdk, on_usage=events.append,
    )
    res = client.transliterate("வணக்கம்", source="ta", target="en")
    assert res.text == "vanakkam"
    assert res.source_code == "ta-IN" and res.target_code == "en-IN"
    assert res.cost_inr == pytest.approx(len("வணக்கம்") / 1000 * 2.0)
    assert sdk.calls[0]["source_language_code"] == "ta-IN"
    assert sdk.calls[0]["target_language_code"] == "en-IN"
    assert events and events[0].product == "transliterate" and events[0].status == "ok"


def test_transliterate_client_odia_uses_od_in_and_validates_inputs():
    sdk = FakeTranslitSDK(output="namaskara")
    client = SarvamTransliterateClient(settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=sdk)
    res = client.transliterate("ନମସ୍କାର", source="or", target="en")
    assert res.source_code == "od-IN"
    with pytest.raises(ValueError):
        client.transliterate("", source="en", target="ta")
    with pytest.raises(ValueError):
        client.transliterate("a" * 1001, source="en", target="ta")
    with pytest.raises(ValueError):
        client.transliterate("hi", source="en", target="en")


def test_transliterate_client_rejects_empty_response():
    events = []
    client = SarvamTransliterateClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeTranslitSDK(output="   "), on_usage=events.append,
    )
    with pytest.raises(SarvamResponseError):
        client.transliterate("hello", source="en", target="hi")
    assert events[0].status == "empty_text"


def test_doc_ai_client_parses_polls_and_orders_blocks(tmp_path: Path):
    f = tmp_path / "sample.pdf"
    f.write_bytes(b"%PDF-1.4 fake")
    events = []
    sleeps = []
    sdk = FakeDocAISDK(statuses=("pending", "completed"), text_blocks=("வணக்கம்", "உலகம்"), pages=2)
    client = SarvamDocAIClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=sdk,
        sleep=sleeps.append, clock=lambda: 0.0, on_usage=events.append,
    )
    parsed = client.parse_file(f, language="ta", content_type="application/pdf")
    assert parsed.job_id == "job-123"
    assert parsed.text == "வணக்கம்\n\nஉலகம்"
    assert parsed.language_code == "ta-IN"
    assert parsed.pages == 2
    assert parsed.cost_inr == pytest.approx(1.0)
    assert sleeps == [5.0]
    assert events and events[0].product == "doc_ai" and events[0].unit == "pages" and events[0].status == "ok"


def test_doc_ai_client_handles_failed_and_timeout_and_empty(tmp_path: Path):
    f = tmp_path / "sample.png"
    f.write_bytes(b"\x89PNG fake")
    fail_client = SarvamDocAIClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeDocAISDK(statuses=("failed",)),
        sleep=lambda _: None, clock=lambda: 0.0,
    )
    with pytest.raises(SarvamResponseError):
        fail_client.parse_file(f, language="en", content_type="image/png")

    now = [0.0]

    def tick():
        now[0] += 50.0
        return now[0]

    timeout_client = SarvamDocAIClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeDocAISDK(statuses=("pending",)),
        sleep=lambda _: None, clock=tick,
    )
    with pytest.raises(SarvamTransientError):
        timeout_client.parse_file(f, language="en", content_type="image/png", job_timeout=90.0)

    empty_client = SarvamDocAIClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeDocAISDK(text_blocks=()),
        sleep=lambda _: None, clock=lambda: 0.0,
    )
    with pytest.raises(SarvamResponseError):
        empty_client.parse_file(f, language="en", content_type="image/png")


# --- route tests -------------------------------------------------------------------------------


def test_tools_routes_parse_and_transliterate_and_enforce_validation(client, app):
    doc_sdk = FakeDocAISDK(statuses=("completed",), text_blocks=("வணக்கம் உலகம்",), pages=1)
    tr_sdk = FakeTranslitSDK(output="vanakkam ulagam")
    app.state.doc_ai_client = SarvamDocAIClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=doc_sdk, sleep=lambda _: None, clock=lambda: 0.0,
    )
    app.state.transliterate_client = SarvamTransliterateClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=tr_sdk,
    )

    assert client.post("/api/tools/transliterate", json={
        "text": "வணக்கம்", "source_language": "ta", "target_language": "en",
    }).status_code == 401

    register(client)

    bad_type = client.post("/api/tools/doc-parse?language=ta", content=b"hi", headers={"Content-Type": "text/plain"})
    assert bad_type.status_code == 415

    bad_lang = client.post("/api/tools/doc-parse?language=fr", content=b"%PDF", headers={"Content-Type": "application/pdf"})
    assert bad_lang.status_code == 422

    too_big = client.post("/api/tools/doc-parse?language=ta", content=b"x" * 5_000_001,
                          headers={"Content-Type": "application/pdf"})
    assert too_big.status_code == 413

    parsed = client.post("/api/tools/doc-parse?language=ta", content=b"%PDF-1.4 ok",
                         headers={"Content-Type": "application/pdf"})
    assert parsed.status_code == 200
    body = parsed.json()
    assert body["text"] == "வணக்கம் உலகம்"
    assert body["pages"] == 1
    assert body["truncated_for_transliterate"] is False

    same = client.post("/api/tools/transliterate", json={
        "text": "வணக்கம்", "source_language": "ta", "target_language": "ta",
    })
    assert same.status_code == 422

    tr = client.post("/api/tools/transliterate", json={
        "text": body["text"], "source_language": "ta", "target_language": "en",
    })
    assert tr.status_code == 200
    assert tr.json()["text"] == "vanakkam ulagam"
    assert tr.json()["target_code"] == "en-IN"
