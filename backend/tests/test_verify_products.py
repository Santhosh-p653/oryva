"""verify_sarvam.py product flags, verify_sarvam_dictate.py and run_eval.py --model, against fakes only."""

from __future__ import annotations

import base64
import importlib.util
import json
import wave
from pathlib import Path
from types import SimpleNamespace

import httpx
import respx

from app.ai.sarvam import CallRateLimiter, RetryPolicy, SarvamDecisionsClient, SarvamDictateClient, SarvamTTSClient
from app.config import SecretStr, Settings

ROOT = Path(__file__).resolve().parents[2]
FAKE = Settings(sarvam_api_key=SecretStr("test-key-do-not-use"))
FAST = CallRateLimiter(1000, 1.0)


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


verify = load("verify_sarvam_p", "scripts/verify_sarvam.py")
dictate = load("verify_sarvam_dictate", "scripts/verify_sarvam_dictate.py")
run_eval = load("run_eval_p", "eval/run_eval.py")


def run(argv, factories, monkeypatch=None):
    lines = []
    code = verify.main(argv, settings=FAKE, out=lines.append, factories=factories)
    return code, "\n".join(lines)


class PrismSDK:
    def __init__(self):
        self.decisions = SimpleNamespace(create=self.create)
        self.calls = 0

    def create(self, **body):
        self.calls += 1
        answers = {q: SimpleNamespace(noul=0.97 if q in ("freed", "q0", "q1", "q2") else 0.02) for q in body["questions"]}
        return SimpleNamespace(answers=answers, usage=SimpleNamespace(input_tokens=100))


def test_prism_flag_makes_one_call_and_reports_cost():
    sdk = PrismSDK()
    factories = {"prism": lambda meter: SarvamDecisionsClient(settings=FAKE, sdk=sdk, retry=RetryPolicy(1), limiter=FAST, on_usage=meter)}
    code, output = run(["--prism", "--yes"], factories)
    assert code == 0 and sdk.calls == 1
    assert "[PASS] prism" in output and "prism: 1 call(s)" in output
    assert "test-key-do-not-use" not in output


def test_tts_flag_stops_at_its_call_cap(tmp_path):
    calls = []

    def convert(**p):
        calls.append(p)
        return SimpleNamespace(request_id="t", audios=[base64.b64encode(b"RIFFdata").decode()])

    sdk = SimpleNamespace(text_to_speech=SimpleNamespace(convert=convert))
    factories = {"tts": lambda meter: SarvamTTSClient(settings=FAKE, sdk=sdk, retry=RetryPolicy(1), limiter=FAST, on_usage=meter)}
    code, output = run(["--tts", "--yes", "--languages", "en,ta,hi", "--out-dir", str(tmp_path)], factories)
    assert len(calls) == verify.PRODUCT_CAPS["tts"][0] == 2
    assert "[SKIP] tts: cap reached" in output and code == 1
    assert (tmp_path / "tts-en.wav").read_bytes() == b"RIFFdata"


def test_product_flags_ask_first_and_send_nothing_when_declined(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt="": "no")
    sdk = PrismSDK()
    factories = {"prism": lambda meter: SarvamDecisionsClient(settings=FAKE, sdk=sdk, retry=RetryPolicy(1), limiter=FAST, on_usage=meter)}
    code, output = run(["--prism"], factories)
    assert code == 2 and sdk.calls == 0 and "INR 0.05" in output


def test_open_weight_lists_models_and_writes_a_run_file_for_run_eval(tmp_path):
    from app.ai.sarvam import SarvamChatClient
    from app.ai.sarvam.usage import TOKEN_PRICING
    from app.content import load_passages

    passage = next(p for p in load_passages() if p.id == "en-aesop-lion-and-mouse")
    quote = "she gnawed it until it parted"
    body = {"questions": [{"prompt": f"What did the Mouse do {i}?", "options": ["She gnawed a rope", "She ran", "She hid", "She slept"],
                           "answer_index": 0, "explanation": "The passage says so.", "evidence": quote} for i in range(3)]}

    def complete(**p):
        return SimpleNamespace(id="c", choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=json.dumps(body)))],
                               usage=SimpleNamespace(prompt_tokens=200, completion_tokens=300, total_tokens=500,
                                                     completion_tokens_details=None, prompt_tokens_details=None))

    chat_sdk = SimpleNamespace(chat=SimpleNamespace(completions_v2=complete))
    prism = PrismSDK()
    run_file = tmp_path / "run.json"
    factories = {
        "list_models": lambda s: {"glm5.3-flash": {"access": "standard", "reasoning": {"default_effort": "high"}},
                                  "sarvam-prism": {"access": "standard"}},
        "chat": lambda meter: SarvamChatClient(settings=FAKE, sdk=chat_sdk, retry=RetryPolicy(1), limiter=FAST,
                                               pricing_by_model=TOKEN_PRICING, on_usage=meter),
        "prism": lambda meter: SarvamDecisionsClient(settings=FAKE, sdk=prism, retry=RetryPolicy(1), limiter=FAST, on_usage=meter),
    }
    code, output = run(["--open-weight", "--yes", "--models", "glm5.3-flash", "--languages", "en",
                        "--write-candidates", str(run_file)], factories)
    assert code == 0, output
    assert "[PASS] model list: glm5.3-flash" in output and "[PASS] glm5.3-flash en: kept 3" in output
    record = json.loads(run_file.read_text(encoding="utf-8"))["candidates"][0]
    assert record["model"] == "glm5.3-flash" and record["usage"]["tokens"] == 500  # the model's own tokens only
    assert record["usage"]["prism_tokens"] == 100 * prism.calls and record["usage"]["prism_cost_inr"] > 0
    assert all(q["prism_probability"] == 0.97 and q["evidence"] == quote for q in record["questions"])
    assert passage.id == record["passage_id"]

    lines = []
    assert run_eval.main(["--model", "glm5.3-flash", "--candidates", str(run_file)], out=lines.append) == 0
    text = "\n".join(lines)
    assert "[PASS] en: validity 100%" in text and "grounding 100%" in text and "Prism pass 100%" in text
    assert 'add "en" to enabled_languages of glm5.3-flash' in text
    lines.clear()
    assert run_eval.main(["--model", "glm5.3-flash"], out=lines.append) == 2  # needs a run file


def wav(path: Path, seconds: float) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * int(8000 * seconds))
    return path


def test_dictate_script_sends_one_request_and_refuses_long_clips(tmp_path):
    reply = {"request_id": "d1", "model": "dictate-v1-2026-11-04", "transcript": "hello", "text": "hello",
             "language_code": "ta-IN", "corrections": [], "degraded": None,
             "usage": {"audio_duration_s": 2.0, "words": 1, "llm_input_tokens": None, "llm_output_tokens": None}}
    client = SarvamDictateClient(settings=FAKE, retry=RetryPolicy(1), limiter=FAST)
    lines = []
    with respx.mock() as router:
        route = router.post("https://api.sarvam.ai/v2/dictate").mock(return_value=httpx.Response(200, json=reply))
        code = dictate.main([str(wav(tmp_path / "a.wav", 2)), "--language", "ta", "--yes"], settings=FAKE,
                            client=client, out=lines.append)
    assert code == 0 and route.call_count == 1
    assert "[PASS] dictate ta-IN" in "\n".join(lines)
    lines.clear()
    assert dictate.main([str(wav(tmp_path / "b.wav", 31)), "--yes"], settings=FAKE, out=lines.append) == 2
    assert dictate.main([str(tmp_path / "missing.wav"), "--yes"], settings=FAKE, out=lines.append) == 2
