"""Offline mock tests for `scripts/narrate_release_video.py` (Bulbul TTS EN + TA narration).

Zero network calls and zero real ffmpeg execution.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

from app.ai.sarvam.tts_client import SpeechChunk, SpeechResult


def _load_script():
    path = Path(__file__).resolve().parents[2] / "scripts" / "narrate_release_video.py"
    spec = importlib.util.spec_from_file_location("narrate_release_video", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class FakeTTS:
    def __init__(self):
        self.calls = []

    def synthesize(self, text, *, language, pace=1.0):
        self.calls.append((language, pace, len(text)))
        return SpeechResult(
            chunks=(SpeechChunk(text_chars=len(text), audio=b"RIFFfakewav", request_id="t1"),),
            language_code=f"{language}-IN",
            speaker="aparna_en_edtech" if language == "en" else "gokul_ta_narration",
            pace=pace,
            characters=len(text),
            cost_inr=0.7,
        )


def test_narrate_release_video_dry_run_and_en_ta_mux(tmp_path: Path):
    mod = _load_script()
    silent = tmp_path / "silent.mp4"
    silent.write_bytes(b"fake-mp4")
    out_dir = tmp_path / "out"

    # Dry run makes zero TTS or ffmpeg calls.
    assert mod.main(["--video", str(silent), "--tag", "v4", "--out-dir", str(out_dir), "--dry-run"]) == 0

    tts = FakeTTS()
    cmds = []

    def fake_run(cmd, **kwargs):
        cmds.append(cmd)
        if "ffprobe" in str(cmd[0]):
            return SimpleNamespace(stdout="25.0\n" if "silent.mp4" in str(cmd[-1]) else "22.5\n")
        # Simulate ffmpeg creating the temp MP4 file.
        Path(cmd[-1]).write_bytes(b"voiced-mp4")
        return SimpleNamespace(returncode=0, stdout="")

    rc = mod.main(
        ["--video", str(silent), "--tag", "v4", "--out-dir", str(out_dir), "--languages", "en,ta"],
        tts_client=tts,
        run_cmd=fake_run,
    )
    assert rc == 0
    assert [c[0] for c in tts.calls] == ["en", "ta"]
    assert (out_dir / "oryva-release-v4.mp4").is_file()
    assert (out_dir / "oryva-release-v4.ta-IN.mp4").is_file()
    assert (out_dir / "oryva-release-v4.en-IN.srt").is_file()
    assert (out_dir / "oryva-release-v4.ta-IN.srt").is_file()
    assert not list(out_dir.glob("*.wav"))
    ffmpeg_cmds = [c for c in cmds if "ffmpeg" in str(c[0])]
    assert len(ffmpeg_cmds) == 2
    assert any("language=tam" in str(x) for x in ffmpeg_cmds[1])
