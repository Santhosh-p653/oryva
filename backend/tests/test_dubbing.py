"""Offline mock tests for Sarvam Content Studio / Dubbing client and `scripts/dub_demo_video.py`.

Zero network calls; every SDK object and HTTP download is a fake.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app.ai.sarvam import (
    DUBBING_TARGET_CODES,
    CallRateLimiter,
    DubbingExport,
    RetryPolicy,
    SarvamDubbingClient,
    SarvamResponseError,
    SarvamTransientError,
)
from app.ai.sarvam.usage import product_cost_inr
from app.config import SecretStr, Settings
from app.languages.codes import api_code
from conftest import register

FAKE = Settings(sarvam_api_key=SecretStr("test-key-do-not-use"))
NO_RETRY = RetryPolicy(max_attempts=1)
FAST = CallRateLimiter(1000, 1.0)


def _load_script():
    path = Path(__file__).resolve().parents[2] / "scripts" / "dub_demo_video.py"
    spec = importlib.util.spec_from_file_location("dub_demo_video", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class FakeDubbingSDK:
    def __init__(self, statuses=("in_progress", "completed"), target_langs=("en-IN", "ta-IN"), exports=("video", "srt")):
        self.statuses = list(statuses)
        self.target_langs = list(target_langs)
        self.exports = list(exports)
        self.calls = []
        self.dubbing = SimpleNamespace(
            create=self._create,
            upload=self._upload,
            start=self._start,
            get_live_status=self._get_live_status,
            get_export_status=self._get_export_status,
        )

    def _create(self, **kwargs):
        self.calls.append(("create", kwargs))
        self.target_langs = list(kwargs["target_language_codes"])
        self.exports = list(kwargs["export_options"])
        return SimpleNamespace(
            status="ok",
            message="created",
            data=SimpleNamespace(job_id="dub-1", upload_url="https://upload.example/signed"),
        )

    def _upload(self, upload_url, file, **kwargs):
        self.calls.append(("upload", upload_url, Path(file).name))
        return httpx.Response(200)

    def _start(self, job_id, **kwargs):
        self.calls.append(("start", job_id))
        return SimpleNamespace(status="ok", message="started", data=SimpleNamespace(job_id=job_id, status="queued"))

    def _get_live_status(self, job_id, **kwargs):
        self.calls.append(("status", job_id))
        state = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return SimpleNamespace(status="ok", message="ok", data=SimpleNamespace(job_id=job_id, status=state, progress=50))

    def _get_export_status(self, job_id, **kwargs):
        self.calls.append(("exports", job_id))
        items = [
            SimpleNamespace(
                id=f"{lang}-{kind}",
                export_type=kind,
                target_language=lang,
                status="completed",
                download_url=f"https://download.example/{lang}.{kind}",
            )
            for lang in self.target_langs
            for kind in self.exports
        ]
        return SimpleNamespace(status="ok", message="ok", data=SimpleNamespace(exports=items))


def test_dubbing_supports_12_languages_and_odia_is_or_in():
    assert len(DUBBING_TARGET_CODES) == 12
    assert "as-IN" in DUBBING_TARGET_CODES
    assert api_code("dubbing", "or") == "or-IN"
    assert product_cost_inr("dubbing", "content-studio-dubbing", 3.0) == pytest.approx(120.0)


def test_dubbing_client_full_lifecycle_and_validation(tmp_path: Path):
    src = tmp_path / "demo.mp4"
    src.write_bytes(b"fake-video")
    events = []
    sleeps = []
    client = SarvamDubbingClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeDubbingSDK(),
        sleep=sleeps.append, clock=lambda: 0.0, on_usage=events.append,
    )
    job_id, exports = client.dub_file(
        src, source_language_code="en-IN", target_language_codes=("en-IN", "ta-IN"),
        export_options=("video", "srt"), estimated_minutes=1.5,
    )
    assert job_id == "dub-1"
    assert sleeps == [5.0]
    assert {(e.target_language, e.export_type) for e in exports} == {
        ("en-IN", "video"), ("en-IN", "srt"), ("ta-IN", "video"), ("ta-IN", "srt"),
    }
    assert events and events[0].product == "dubbing" and events[0].status == "ok"

    with pytest.raises(ValueError):
        client.create_job(source_language_code="en-IN", target_language_codes=("od-IN",))

    fail_client = SarvamDubbingClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeDubbingSDK(statuses=("failed",)),
        sleep=lambda _: None, clock=lambda: 0.0,
    )
    with pytest.raises(SarvamResponseError):
        fail_client.wait_for_completion("dub-1")

    now = [0.0]

    def tick():
        now[0] += 1000.0
        return now[0]

    timeout_client = SarvamDubbingClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeDubbingSDK(statuses=("in_progress",)),
        sleep=lambda _: None, clock=tick,
    )
    with pytest.raises(SarvamTransientError):
        timeout_client.wait_for_completion("dub-1", job_timeout=1800.0)


def test_dub_demo_video_script_dry_run_decline_cap_and_all_subtitles(tmp_path: Path):
    mod = _load_script()
    src = tmp_path / "oryva-v3.mp4"
    src.write_bytes(b"fake-mp4")
    vdir = tmp_path / "videos"
    sdir = tmp_path / "subs"

    # Dry run makes zero calls.
    assert mod.main(["--input", str(src), "--minutes", "1.5", "--all-subtitles", "--dry-run"]) == 0

    # Rupee cap blocks oversized job.
    assert mod.main(["--input", str(src), "--minutes", "5.0", "--all-subtitles", "--max-inr", "100"]) == 2

    # Declining prompt makes zero calls.
    fake_client = SarvamDubbingClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=FakeDubbingSDK(),
        sleep=lambda _: None, clock=lambda: 0.0,
    )
    assert mod.main(
        ["--input", str(src), "--minutes", "1.5", "--video-dir", str(vdir), "--subtitles-dir", str(sdir)],
        client=fake_client, input_fn=lambda _: "n",
    ) == 0
    assert not vdir.exists()

    # Confirming saves EN/TA dubbed videos + SRT subtitles for all 12 languages.
    def fake_get(url, **kwargs):
        return httpx.Response(200, content=f"downloaded:{url}".encode("utf-8"), request=httpx.Request("GET", url))

    rc = mod.main(
        [
            "--input", str(src), "--minutes", "1.5", "--all-subtitles", "--max-inr", "2000",
            "--video-dir", str(vdir), "--subtitles-dir", str(sdir), "--yes",
        ],
        client=fake_client, http_get=fake_get,
    )
    assert rc == 0
    assert (vdir / "oryva-demo.en-IN.mp4").is_file()
    assert (vdir / "oryva-demo.ta-IN.mp4").is_file()
    assert len(list(sdir.glob("oryva-demo.*.srt"))) == 12
    assert (sdir / "oryva-demo.or-IN.srt").is_file()
    assert (sdir / "oryva-demo.as-IN.srt").is_file()


def test_dubbing_routes_validate_start_poll_and_export(client, app):
    sdk = FakeDubbingSDK(statuses=("completed",), target_langs=("or-IN",), exports=("video", "srt"))
    app.state.dubbing_client = SarvamDubbingClient(
        settings=FAKE, retry=NO_RETRY, limiter=FAST, sdk=sdk,
        sleep=lambda _: None, clock=lambda: 0.0,
    )
    app.state.ai_budget_inr = 100.0

    assert client.post("/api/tools/dub?source=en&target=or", content=b"mp4",
                       headers={"Content-Type": "video/mp4"}).status_code == 401

    register(client)

    assert client.post("/api/tools/dub?source=en&target=ta", content=b"txt",
                       headers={"Content-Type": "text/plain"}).status_code == 415
    assert client.post("/api/tools/dub?source=en&target=en", content=b"mp4",
                       headers={"Content-Type": "video/mp4"}).status_code == 422
    assert client.post("/api/tools/dub?source=en&target=fr", content=b"mp4",
                       headers={"Content-Type": "video/mp4"}).status_code == 422
    assert client.post("/api/tools/dub?source=en&target=ta&exports=pdf", content=b"mp4",
                       headers={"Content-Type": "video/mp4"}).status_code == 422
    assert client.get("/api/tools/dub/bad!id").status_code == 422

    started = client.post("/api/tools/dub?source=en&target=or&exports=video,srt",
                          content=b"fake-video-bytes", headers={"Content-Type": "video/mp4"})
    assert started.status_code == 202
    body = started.json()
    assert body["job_id"] == "dub-1"
    assert body["target_code"] == "or-IN"
    assert body["exports"] == ["video", "srt"]

    polled = client.get("/api/tools/dub/dub-1")
    assert polled.status_code == 200
    status_body = polled.json()
    assert status_body["status"] == "completed"
    assert {e["export_type"] for e in status_body["exports"]} == {"video", "srt"}
    assert all(e["download_url"] for e in status_body["exports"])
