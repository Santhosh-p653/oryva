"""Client-side rate limiter. It waits instead of rejecting.

This protects the provider quota from our own bursts. It is not Sarvam's published limit.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable


# Calls per minute per API family, each kept under Sarvam's Pay-as-you-go limit
# (https://docs.sarvam.ai/api/getting-started/rate-limits, checked 2026-12-27). Limits are per account.
#   chat        sarvam-105b                 limit 60   -> 50
#   open_weight glm5.3-flash, deepseek...   limit 50   -> 45 (a separate pool from sarvam-105b)
#   prism       sarvam-prism                limit 120  -> 100
#   tts         Bulbul REST                 limit 150  -> 120
#   translate     /translate                  limit 60   -> 50
#   transliterate /transliterate              limit 50   -> 45 (shared with Language ID)
#   doc_ai        /doc-ai/v1 (incl. poll)     dashboard  -> 15 (conservative until confirmed)
#   samvaad       signed URL proxy            dashboard  -> 30 (conservative until confirmed)
#   dubbing       /dubbing/jobs (incl. poll)  dashboard  -> 10 (conservative until confirmed)
#   stt_batch     batch STT jobs (incl. poll) limit 20   -> 15
#   dictate       Dictate clip                limit 150  -> 120
FAMILY_LIMITS: dict[str, int] = {
    "chat": 50,
    "open_weight": 45,
    "prism": 100,
    "tts": 120,
    "translate": 50,
    "transliterate": 45,
    "doc_ai": 15,
    "samvaad": 30,
    "dubbing": 10,
    "stt_batch": 15,
    "dictate": 120,
}
_shared: dict[str, "CallRateLimiter"] = {}
_shared_lock = threading.Lock()


def family_limiter(family: str) -> "CallRateLimiter":
    """One process-wide limiter per API family, shared by every client of that family."""
    if family not in FAMILY_LIMITS:
        raise ValueError(f"unknown API family: {family}")
    with _shared_lock:
        if family not in _shared:
            _shared[family] = CallRateLimiter(FAMILY_LIMITS[family], 60.0)
        return _shared[family]


class CallRateLimiter:
    def __init__(
        self,
        max_calls: int,
        period_seconds: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if max_calls < 1 or period_seconds <= 0:
            raise ValueError("max_calls must be at least 1 and period_seconds above 0")
        self._max_calls = max_calls
        self._period = period_seconds
        self._clock = clock
        self._sleep = sleep
        self._calls: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        """Block until a call is allowed, then record it."""
        while True:
            with self._lock:
                now = self._clock()
                while self._calls and now - self._calls[0] >= self._period:
                    self._calls.popleft()
                if len(self._calls) < self._max_calls:
                    self._calls.append(now)
                    return
                wait = self._period - (now - self._calls[0])
            self._sleep(max(wait, 0.0))
