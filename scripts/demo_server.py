"""Backend for recording the demo video (docs/demo/context.md). Run by the user, never by tests.

Same app as `uvicorn app.main:get_app --factory`, with demo-only guards around Sarvam calls
(AGENTS.md, rule 6 exception for the demo):
- at most MAX_CALLS real Sarvam requests per run, counted per attempt;
- no retries, and after any 402 or 429 every further call is refused;
- each call's status and token counts go to <data dir>/sarvam_calls.jsonl. No key, prompt or reply is logged.

The database is a throwaway SQLite file in the data dir (default E:\\tmp\\oryva-demo), set up with
`alembic upgrade head` before uvicorn starts. The key is read only through backend/app/config.py.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

MAX_CALLS = 10
ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DATA = Path(os.environ.get("ORYVA_DEMO_DIR", r"E:\tmp\oryva-demo"))


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    db = DATA / "demo.db"
    if db.exists():
        db.unlink()  # fresh data every recording
    os.environ["ORYVA_DATABASE_URL"] = f"sqlite:///{db.as_posix()}"
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, check=True)

    sys.path.insert(0, str(BACKEND))
    import uvicorn

    from app.ai.sarvam import client as chat_mod
    from app.ai.sarvam import dictate_client as dictate_mod
    from app.ai.sarvam import usage as usage_mod
    from app.ai.sarvam.errors import SarvamError

    log_path = DATA / "sarvam_calls.jsonl"
    log_path.write_text("", encoding="utf-8")
    lock = threading.Lock()
    state = {"calls": 0, "stopped": None}
    original = chat_mod.call_with_retry

    def write(entry: dict) -> None:
        with lock, log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time(), 1), **entry}) + "\n")

    class DemoCapReached(SarvamError):
        public_message = "The demo limit for AI calls was reached."

    def guarded(call, *, retry, **kwargs):
        def once():
            with lock:
                if state["stopped"]:
                    raise DemoCapReached(f"demo stopped: {state['stopped']}")
                if state["calls"] >= MAX_CALLS:
                    state["stopped"] = f"cap of {MAX_CALLS} calls reached"
                    raise DemoCapReached(state["stopped"])
                state["calls"] += 1
                n = state["calls"]
            try:
                result = call()
            except Exception as err:
                status = getattr(err, "status_code", None)
                write({"call": n, "label": kwargs.get("label"), "ok": False, "status": status})
                if status in (402, 429):
                    with lock:
                        state["stopped"] = f"HTTP {status}"
                raise
            write({"call": n, "label": kwargs.get("label"), "ok": True})
            return result

        return original(once, retry=chat_mod.RetryPolicy(max_attempts=1), **kwargs)

    chat_mod.call_with_retry = guarded
    dictate_mod.call_with_retry = guarded

    original_add = usage_mod.UsageLog.add

    def add(self, record):
        write({
            "usage": True,
            "model": record.model,
            "prompt_tokens": record.prompt_tokens,
            "completion_tokens": record.completion_tokens,
            "reasoning_tokens": record.reasoning_tokens,
            "total_tokens": record.total_tokens,
            "latency_seconds": round(record.latency_seconds, 2),
        })
        return original_add(self, record)

    usage_mod.UsageLog.add = add

    os.chdir(BACKEND)
    uvicorn.run("app.main:get_app", factory=True, host="127.0.0.1", port=8000, log_level="warning")


if __name__ == "__main__":
    main()
