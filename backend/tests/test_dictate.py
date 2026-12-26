"""Dictate client and language map. No network: respx intercepts every HTTP call."""

import logging

import httpx
import pytest
import respx

from app.ai.sarvam import (
    CallRateLimiter,
    RetryPolicy,
    SarvamAuthError,
    SarvamDictateClient,
    SarvamRateLimitedError,
    SarvamResponseError,
    SarvamTransientError,
)
from app.config import AINotConfiguredError, SecretStr, Settings
from app.languages import LanguageError
from app.languages.dictate import DICTATE_CODES, dictate_code

FAKE = "test-key-do-not-use"
URL = "https://api.sarvam.ai/v2/dictate"
AUDIO = b"RIFF....fake-audio-bytes"


def ok_body(text="hello there", transcript="um hello there", degraded=None, seconds=6.0, language="en-IN"):
    return {
        "request_id": "req-1",
        "model": "dictate-v1-2026-11-04",
        "transcript": transcript,
        "text": text,
        "language_code": language,
        "corrections": [],
        "degraded": degraded,
        "usage": {"audio_duration_s": seconds, "words": 3, "llm_input_tokens": 10, "llm_output_tokens": 3},
    }


def error_body(code="x_error", request_id="req-9"):
    return {"error": {"message": "private detail", "code": code, "request_id": request_id}}


class Sleeps(list):
    def __call__(self, seconds):
        self.append(seconds)


@pytest.fixture
def sleeps():
    return Sleeps()


def make(sleeps, **kwargs):
    kwargs.setdefault("settings", Settings(sarvam_api_key=SecretStr(FAKE)))
    kwargs.setdefault("sleep", sleeps)
    kwargs.setdefault("random_fn", lambda: 0.0)
    kwargs.setdefault("limiter", CallRateLimiter(1000, 1.0))
    return SarvamDictateClient(**kwargs)


def test_sends_documented_request_and_maps_the_response(sleeps):
    client = make(sleeps)
    with respx.mock(assert_all_called=True) as router:
        route = router.post(URL).mock(return_value=httpx.Response(200, json=ok_body()))
        result = client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")

    request = route.calls[0].request
    assert request.headers["api-subscription-key"] == FAKE
    assert request.headers["content-type"].startswith("multipart/form-data")
    body = request.content
    assert b'name="language_code"' in body and b"en-IN" in body
    assert b'name="style"' in body and b'"preset"' in body and b"none" in body
    assert b'filename="clip.webm"' in body and AUDIO in body
    assert b"auto" not in body

    assert result.text == "hello there"
    assert result.transcript == "um hello there"
    assert result.degraded is None
    assert result.audio_seconds == 6.0
    assert result.request_id == "req-1"
    assert result.cost_inr == pytest.approx(6 / 60 * 0.5)
    assert client.audio_seconds_total == 6.0


def test_degraded_clip_is_reported_and_not_billed(sleeps):
    client = make(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(200, json=ok_body(degraded="llm_timeout")))
        result = client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert result.degraded == "llm_timeout"
    assert result.cost_inr == 0.0


def test_silence_returns_empty_text_without_error(sleeps):
    client = make(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(200, json=ok_body(text="", transcript="")))
        assert client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN").text == ""


def test_malformed_response_raises(sleeps):
    client = make(sleeps)
    body = ok_body()
    del body["transcript"]
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(200, json=body))
        with pytest.raises(SarvamResponseError) as info:
            client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert "hello there" not in str(info.value)


@pytest.mark.parametrize(
    ("audio", "content_type", "code"),
    [
        (b"", "audio/webm", "en-IN"),
        (b"x" * 10_000_001, "audio/webm", "en-IN"),
        (AUDIO, "text/plain", "en-IN"),
        (AUDIO, "audio/webm", "auto"),
        (AUDIO, "audio/webm", "xx-IN"),
    ],
)
def test_bad_input_is_rejected_before_any_request(sleeps, audio, content_type, code):
    client = make(sleeps)
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        with pytest.raises(ValueError):
            client.transcribe(audio, content_type=content_type, language_code=code)
    assert route.call_count == 0


def test_no_key_raises_before_any_request(sleeps):
    client = SarvamDictateClient(settings=Settings(sarvam_api_key=None), sleep=sleeps)
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        with pytest.raises(AINotConfiguredError):
            client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert route.call_count == 0


def test_bad_key_is_not_retried_and_hides_provider_text(sleeps):
    client = make(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=httpx.Response(403, json=error_body("invalid_api_key_error")))
        with pytest.raises(SarvamAuthError) as info:
            client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert route.call_count == 1 and sleeps == []
    assert "private detail" not in str(info.value) + info.value.public_message
    assert FAKE not in str(info.value)


def test_retries_503_then_succeeds_and_honours_retry_after_on_429(sleeps):
    client = make(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(
            side_effect=[
                httpx.Response(503, json=error_body("model_overloaded"), headers={"Retry-After": "1"}),
                httpx.Response(429, json=error_body("rate_limit_exceeded_error"), headers={"Retry-After": "5"}),
                httpx.Response(200, json=ok_body()),
            ]
        )
        client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert route.call_count == 3
    assert sleeps == [1.0, 5.0]


def test_gives_up_after_max_attempts_and_long_retry_after(sleeps):
    client = make(sleeps, retry=RetryPolicy(max_attempts=2))
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=httpx.Response(503, json=error_body()))
        with pytest.raises(SarvamTransientError):
            client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert route.call_count == 2

    with respx.mock() as router:
        route = router.post(URL).mock(
            return_value=httpx.Response(429, json=error_body(), headers={"Retry-After": "600"})
        )
        with pytest.raises(SarvamRateLimitedError):
            make(sleeps).transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert route.call_count == 1


def test_timeout_is_retried(sleeps):
    client = make(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(side_effect=[httpx.ReadTimeout("slow"), httpx.Response(200, json=ok_body())])
        client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert route.call_count == 2


def test_logs_have_no_key_audio_or_text(sleeps, caplog):
    client = make(sleeps)
    with caplog.at_level(logging.INFO, logger="oryva.sarvam"):
        with respx.mock() as router:
            router.post(URL).mock(
                side_effect=[httpx.Response(503, json=error_body()), httpx.Response(200, json=ok_body())]
            )
            client.transcribe(AUDIO, content_type="audio/webm", language_code="en-IN")
    assert FAKE not in caplog.text and "hello there" not in caplog.text and "fake-audio" not in caplog.text


# ---- language map ---------------------------------------------------------------------------


def test_dictate_map_has_the_23_documented_languages():
    assert len(DICTATE_CODES) == 23
    assert len(set(DICTATE_CODES.values())) == 23
    assert all(v.endswith("-IN") for v in DICTATE_CODES.values())


def test_odia_uses_or_in_for_dictate_unlike_chat():
    assert dictate_code("or") == "or-IN"


def test_all_target_languages_have_a_dictate_code():
    for code in ["en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "or"]:
        assert dictate_code(code)


def test_unsupported_voice_language_returns_structured_error():
    with pytest.raises(LanguageError) as info:
        dictate_code("fr")
    body = info.value.to_dict()["error"]
    assert body["code"] == "dictate_language_unsupported"
    assert body["language"] == "fr"
    assert "ta" in body["details"]["voice_languages"]
