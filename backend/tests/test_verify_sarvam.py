"""Tests for scripts/verify_sarvam.py against mocks. The script itself is never run for real here."""

import importlib.util
from pathlib import Path

import httpx
import pytest
import respx

from app.ai.sarvam import CallRateLimiter, RetryPolicy, SarvamChatClient
from app.config import SecretStr, Settings

FAKE = "test-key-do-not-use"
URL = "https://api.sarvam.ai/v2/chat/completions"
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "verify_sarvam.py"

spec = importlib.util.spec_from_file_location("verify_sarvam", SCRIPT)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)

SETTINGS = Settings(sarvam_api_key=SecretStr(FAKE))


def reply(text, finish_reason="stop", tokens=20):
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
            "usage": {"prompt_tokens": 10, "completion_tokens": tokens - 10, "total_tokens": tokens},
        },
    )


def make_client():
    return SarvamChatClient(
        settings=SETTINGS,
        retry=RetryPolicy(max_attempts=1),
        limiter=CallRateLimiter(1000, 1.0),
        sleep=lambda s: None,
    )


def run(argv, client=None, settings=SETTINGS):
    lines = []
    code = verify.main(argv, settings=settings, client=client, out=lines.append)
    return code, "\n".join(lines)


def test_all_checks_pass_within_budget():
    with respx.mock() as router:
        route = router.post(URL).mock(side_effect=[reply("Hello there"), reply("வணக்கம்")])
        code, output = run(["--yes"], make_client())
    assert code == 0
    assert route.call_count == verify.MAX_CALLS
    assert output.count("[PASS]") == 2
    assert "All checks passed." in output
    assert FAKE not in output


def test_request_stays_inside_the_token_cap():
    with respx.mock() as router:
        route = router.post(URL).mock(side_effect=[reply("Hi"), reply("வணக்கம்")])
        run(["--yes"], make_client())
    for call in route.calls:
        sent = httpx.Response(200, content=call.request.content).json()
        assert sent["max_tokens"] == verify.MAX_TOKENS_PER_CALL
        assert sent["model"] == "sarvam-105b"


def test_tamil_check_fails_without_tamil_script():
    with respx.mock() as router:
        router.post(URL).mock(side_effect=[reply("Hello"), reply("Hello again")])
        code, output = run(["--yes"], make_client())
    assert code == 1
    assert "no Tamil script" in output


def test_api_failure_is_reported_without_provider_text():
    body = {"error": {"message": "do not show me", "code": "invalid_api_key_error", "request_id": "req-7"}}
    with respx.mock() as router:
        route = router.post(URL).mock(return_value=httpx.Response(403, json=body))
        code, output = run(["--yes"], make_client())
    assert code == 1
    assert route.call_count == verify.MAX_CALLS  # retries are off: one request per check
    assert "request_id=req-7" in output
    assert "do not show me" not in output
    assert FAKE not in output


def test_missing_key_exits_before_any_request():
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        code, output = run(["--yes"], settings=Settings(sarvam_api_key=None))
    assert code == 2
    assert route.call_count == 0
    assert "missing" in output


def test_declining_the_prompt_sends_nothing(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt="": "no")
    with respx.mock(assert_all_called=False) as router:
        route = router.post(URL)
        code, output = run([], make_client())
    assert code == 2
    assert route.call_count == 0
    assert "Nothing was sent" in output


def test_token_budget_skips_remaining_checks():
    big = verify.MAX_TOTAL_TOKENS
    with respx.mock() as router:
        route = router.post(URL).mock(side_effect=[reply("Hello", tokens=big), reply("வணக்கம்")])
        code, output = run(["--yes"], make_client())
    assert route.call_count == 1
    assert code == 1
    assert "[SKIP]" in output


def test_truncated_reply_is_explained_and_counted():
    with respx.mock() as router:
        router.post(URL).mock(return_value=reply("", finish_reason="length", tokens=300))
        code, output = run(["--yes"], make_client())
    assert code == 1
    assert "finish_reason=length" in output
    assert "Raise MAX_TOKENS_PER_CALL" in output
    assert "Tokens used: 600" in output


def test_has_tamil():
    assert verify.has_tamil("வணக்கம்")
    assert not verify.has_tamil("Hello")
