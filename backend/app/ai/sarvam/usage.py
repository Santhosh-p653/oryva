"""Usage and cost records for Sarvam calls.

Prices are never built in. Pass a Pricing from the Sarvam price list, or cost stays None.
Records are kept in memory only. They hold no prompts and no responses.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class Pricing:
    input_per_million: float
    output_per_million: float
    currency: str = "USD"


@dataclass(frozen=True)
class UsageRecord:
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    reasoning_tokens: int
    cached_tokens: int
    latency_seconds: float
    attempts: int
    response_id: str | None
    cost: float | None
    currency: str | None


def compute_cost(pricing: Pricing | None, prompt_tokens: int, completion_tokens: int) -> float | None:
    """Reasoning tokens are billed as completion tokens, so they are already included."""
    if pricing is None:
        return None
    return (
        prompt_tokens * pricing.input_per_million + completion_tokens * pricing.output_per_million
    ) / 1_000_000


class UsageLog:
    def __init__(self) -> None:
        self._records: list[UsageRecord] = []
        self._lock = threading.Lock()

    def add(self, record: UsageRecord) -> None:
        with self._lock:
            self._records.append(record)

    @property
    def records(self) -> tuple[UsageRecord, ...]:
        with self._lock:
            return tuple(self._records)

    @property
    def total_tokens(self) -> int:
        return sum(r.total_tokens for r in self.records)

    @property
    def total_cost(self) -> float | None:
        """None when no record has a known cost."""
        costs = [r.cost for r in self.records if r.cost is not None]
        return sum(costs) if costs else None
