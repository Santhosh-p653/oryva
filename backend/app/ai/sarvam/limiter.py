"""Client-side rate limiter. It waits instead of rejecting.

This protects the provider quota from our own bursts. It is not Sarvam's published limit.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable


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
