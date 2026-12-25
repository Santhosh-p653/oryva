"""Usage and cost records for Sarvam calls.

The client takes prices explicitly; pass SARVAM_105B_PRICING or another Pricing, or cost stays None.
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


# Sarvam list price for sarvam-105b, ₹ per 1M tokens, the same on every plan. Introductory price
# through the end of 2026 (https://docs.sarvam.ai/api/getting-started/pricing, checked 2026-12-25).
# Reasoning tokens are billed as output. Cached input (₹0.25 per 1M) is not modelled, so the estimate
# is slightly high when the cache is hit. Review before 2027.
SARVAM_105B_PRICING = Pricing(input_per_million=10.0, output_per_million=25.0, currency="INR")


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
