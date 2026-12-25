"""Tests for the Sarvam layer. No network: respx intercepts every HTTP call."""

import logging

import httpx
import pytest
import respx

from app.ai.sarvam import (
    CallRateLimiter,
    Pricing,
    RetryPolicy,
    SarvamAuthError,
    SarvamBadRequestError,
    SarvamChatClient,
    SarvamInsufficientCreditsError,
    SarvamRateLimitedError,
    SarvamResponseError,
    SarvamTransientError,
)
from app.config import AINotConfiguredError, SecretStr, Settings

FAKE = "test-key-do-not-use"
URL = "https://api.sarvam.ai/v2/chat/completions"
MESSAGES = [{"role": "user", "content": "Say hello."}]


def ok_body(content="Hello", finish_reason="stop", usage=True):
    body = {
        "id": "resp-1",
        "choices": [
            {
                "finish_reason": finish_reason,
                "index": 0,
                "message": {"content": content, "role": "assistant"},
            }
        ],
        "created": 1735689600,
        "model": "sarvam-105b",
        "object": "chat.completion",
    }
    if usage:
        body["usage"] = {
            "prompt_tokens": 10,
            "completion_tokens": 5,
            "total_tokens": 15,
            "completion_tokens_details": {"reasoning_tokens": 2},
            "prompt_tokens_details": {"cached_tokens": 4},
        }
    return body


def error_body(code="x_error", request_id="req-9"):
    return {"error": {"message": "secret prompt echo", "code": code, "request_id": request_id}}


class Sleeps(list):
    def __call__(self, seconds):
        self.append(seconds)


@pytest.fixture
def sleeps():
    return Sleeps()


def make_client(sleeps, **kwargs):
    kwargs.setdefault("settings", Settings(sarvam_api_key=SecretStr(FAKE)))
    kwargs.setdefault("sleep", sleeps)
    kwargs.setdefault("random_fn", lambda: 0.0)
    kwargs.setdefault("limiter", CallRateLimiter(1000, 1.0))
    return SarvamChatClient(**kwargs)


def test_success_sends_documented_request_and_records_usage(sleeps):
    pricing = Pricing(input_per_million=2.0, output_per_million=4.0)
    client = make_client(sleeps, pricing=pricing)
    with respx.mock(assert_all_called=True) as router:
        route = router.post(URL).mock(return_value=httpx.Response(200, json=ok_body()))
        result = client.complete(MESSAGES, max_tokens=50, temperature=0.2, reasoning_effort="low")

    request = route.calls[0].request
    assert request.headers["api-subscription-key"] == FAKE
    sent = httpx.Response(200, content=request.content).json()
    assert sent["model"] == "sarvam-105b"
    assert sent["max_tokens"] == 50
    assert sent["messages"] == MESSAGES
    assert sent["temperature"] == 0.2
    assert sent["reasoning_effort"] == "low"

    assert result.text == "Hello"
    assert result.finish_reason == "stop"
    usage = result.usage
    assert (usage.prompt_tokens, usage.completion_tokens, usage.total_tokens) == (10, 5, 15)
    assert (usage.reasoning_tokens, usage.cached_tokens, usage.attempts) == (2, 4, 1)
    assert usage.cost == pytest.approx((10 * 2.0 + 5 * 4.0) / 1_000_000)
    assert client.usage_log.records == (usage,)
    assert client.usage_log.total_tokens == 15


def test_cost_is_none_without_pricing(sleeps):
    client = make_client(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(200, json=ok_body()))
        result = client.complete(MESSAGES, max_tokens=50)
    assert result.usage.cost is None
    assert client.usage_log.total_cost is None


def test_missing_usage_is_recorded_as_zero(sleeps):
    client = make_client(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(200, json=ok_body(usage=False)))
        result = client.complete(MESSAGES, max_tokens=50)
    assert result.usage.total_tokens == 0


def test_no_key_raises_before_any_call(sleeps):
    client = SarvamChatClient(settings=Settings(sarvam_api_key=None), sleep=sleeps)
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        with pytest.raises(AINotConfiguredError):
            client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 0


@pytest.mark.parametrize(
    "messages",
    [[], [{"role": "user"}], [{"role": "user", "content": "  "}], [{"content": "hi"}], ["hi"]],
)
def test_invalid_messages_rejected_without_calling(sleeps, messages):
    client = make_client(sleeps)
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        with pytest.raises(ValueError):
            client.complete(messages, max_tokens=50)
    assert route.call_count == 0


@pytest.mark.parametrize("max_tokens", [0, -1, None, True, 1.5])
def test_max_tokens_must_be_positive_int(sleeps, max_tokens):
    with pytest.raises(ValueError):
        make_client(sleeps).complete(MESSAGES, max_tokens=max_tokens)


@pytest.mark.parametrize(
    ("status", "error_type"),
    [
        (401, SarvamAuthError),
        (403, SarvamAuthError),
        (402, SarvamInsufficientCreditsError),
        (400, SarvamBadRequestError),
        (404, SarvamBadRequestError),
        (413, SarvamBadRequestError),
    ],
)
def test_non_retryable_errors_are_not_retried(sleeps, status, error_type):
    client = make_client(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=httpx.Response(status, json=error_body()))
        with pytest.raises(error_type) as info:
            client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 1
    assert sleeps == []
    assert info.value.status_code == status
    assert info.value.request_id == "req-9"


def test_error_text_has_no_key_prompt_or_provider_message(sleeps):
    client = make_client(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(403, json=error_body()))
        with pytest.raises(SarvamAuthError) as info:
            client.complete(MESSAGES, max_tokens=50)
    text = str(info.value) + info.value.public_message
    assert FAKE not in text
    assert "secret prompt echo" not in text
    assert "Say hello" not in text


def test_server_error_then_success_retries_with_backoff(sleeps):
    client = make_client(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(
            side_effect=[
                httpx.Response(503, json=error_body("model_overloaded")),
                httpx.Response(502, json=error_body("model_call_failed")),
                httpx.Response(200, json=ok_body()),
            ]
        )
        result = client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 3
    assert sleeps == [1.0, 2.0]
    assert result.usage.attempts == 3


def test_gives_up_after_max_attempts(sleeps):
    client = make_client(sleeps, retry=RetryPolicy(max_attempts=3))
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=httpx.Response(503, json=error_body()))
        with pytest.raises(SarvamTransientError):
            client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 3
    assert len(sleeps) == 2
    assert client.usage_log.records == ()


def test_rate_limit_honours_retry_after(sleeps):
    client = make_client(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(
            side_effect=[
                httpx.Response(429, json=error_body("rate_limit"), headers={"Retry-After": "5"}),
                httpx.Response(200, json=ok_body()),
            ]
        )
        client.complete(MESSAGES, max_tokens=50)
    assert sleeps == [5.0]


def test_rate_limit_with_very_long_retry_after_is_not_retried(sleeps):
    client = make_client(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(
            return_value=httpx.Response(429, json=error_body(), headers={"Retry-After": "600"})
        )
        with pytest.raises(SarvamRateLimitedError) as info:
            client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 1
    assert info.value.retry_after == 600.0


def test_timeout_and_connection_errors_are_retried(sleeps):
    client = make_client(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(
            side_effect=[httpx.ReadTimeout("slow"), httpx.ConnectError("down"), httpx.Response(200, json=ok_body())]
        )
        result = client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 3
    assert result.text == "Hello"


def test_single_attempt_policy_makes_exactly_one_call(sleeps):
    client = make_client(sleeps, retry=RetryPolicy(max_attempts=1))
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=httpx.Response(503, json=error_body()))
        with pytest.raises(SarvamTransientError):
            client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 1


@pytest.mark.parametrize(
    "body",
    [
        ok_body(content=""),
        ok_body(content="   "),
        ok_body(finish_reason="length"),
        ok_body(finish_reason="content_filter"),
    ],
)
def test_unusable_responses_raise_response_error(sleeps, body):
    client = make_client(sleeps)
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=httpx.Response(200, json=body))
        with pytest.raises(SarvamResponseError):
            client.complete(MESSAGES, max_tokens=50)
    assert route.call_count == 1
    # The call was billed, so its usage is still recorded.
    assert len(client.usage_log.records) == 1
    assert client.usage_log.total_tokens == 15


def test_unusable_response_message_has_safe_detail_only(sleeps):
    body = ok_body(content="", finish_reason="length")
    body["choices"][0]["message"]["reasoning_content"] = "private chain of thought"
    client = make_client(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(200, json=body))
        with pytest.raises(SarvamResponseError) as info:
            client.complete(MESSAGES, max_tokens=50)
    text = str(info.value)
    assert "finish_reason=length" in text
    assert "has_text=False" in text
    assert "has_reasoning=True" in text
    assert "max_tokens_hit=True" in text
    assert "private chain of thought" not in text


def test_empty_choices_raise_response_error(sleeps):
    body = ok_body()
    body["choices"] = []
    client = make_client(sleeps)
    with respx.mock() as router:
        router.post(URL).mock(return_value=httpx.Response(200, json=body))
        with pytest.raises(SarvamResponseError):
            client.complete(MESSAGES, max_tokens=50)


def test_logs_have_no_key_or_prompt(sleeps, caplog):
    client = make_client(sleeps)
    with caplog.at_level(logging.INFO, logger="oryva.sarvam"):
        with respx.mock() as router:
            router.post(URL).mock(
                side_effect=[httpx.Response(503, json=error_body()), httpx.Response(200, json=ok_body())]
            )
            client.complete(MESSAGES, max_tokens=50)
    assert caplog.text
    assert FAKE not in caplog.text
    assert "Say hello" not in caplog.text


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.slept = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def test_limiter_allows_burst_then_waits():
    clock = FakeClock()
    limiter = CallRateLimiter(2, 10.0, clock=clock, sleep=clock.sleep)
    limiter.acquire()
    limiter.acquire()
    assert clock.slept == []
    limiter.acquire()
    assert clock.slept == [10.0]


def test_limiter_frees_slots_as_time_passes():
    clock = FakeClock()
    limiter = CallRateLimiter(1, 5.0, clock=clock, sleep=clock.sleep)
    limiter.acquire()
    clock.now = 6.0
    limiter.acquire()
    assert clock.slept == []


@pytest.mark.parametrize(("calls", "period"), [(0, 1.0), (1, 0), (1, -1.0)])
def test_limiter_rejects_bad_settings(calls, period):
    with pytest.raises(ValueError):
        CallRateLimiter(calls, period)
