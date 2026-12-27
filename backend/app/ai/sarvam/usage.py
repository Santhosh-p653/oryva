"""Usage and cost records for Sarvam calls.

The client takes prices explicitly; pass SARVAM_105B_PRICING or another Pricing, or cost stays None.
Records are kept in memory only. They hold no prompts and no responses.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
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


# --- prices for every product Oryva uses (₹, excluding GST) --------------------------------------
# Source: https://docs.sarvam.ai/api/getting-started/pricing (checked 2026-12-27). Pay-as-you-go rates;
# token prices are the same on every plan. Introductory prices (sarvam-105b, deepseekv4.1-flash-1214) run
# through the end of 2026: recheck them in January 2027. Cached input is not modelled.
TOKEN_PRICING: dict[str, Pricing] = {
    "sarvam-105b": SARVAM_105B_PRICING,
    "glm5.3-flash": Pricing(input_per_million=13.5, output_per_million=45.0, currency="INR"),
    "deepseekv4.1-flash-1214": Pricing(input_per_million=14.0, output_per_million=55.0, currency="INR"),
    # Prism bills input tokens only; output is always 0.
    "sarvam-prism": Pricing(input_per_million=4.0, output_per_million=0.0, currency="INR"),
}
TTS_INR_PER_1000_CHARS = {"bulbul:v4-flash": 2.00}
TRANSLATE_INR_PER_1000_CHARS = {"mayura:v1": 2.00}
TRANSLITERATE_INR_PER_1000_CHARS = 2.00
DOC_AI_PARSE_INR_PER_PAGE = 0.50
DUBBING_INR_PER_MINUTE = 40.0  # Pay-as-you-go per source minute per target language (docs, 2026-12-27)
STT_INR_PER_MINUTE = {"saaras:v4": 0.49}  # batch, billed per second
DICTATE_INR_PER_MINUTE = 0.50


def product_cost_inr(product: str, model: str, units: float) -> float | None:
    """Cost of `units` of a non-token product: characters for tts/translate/transliterate, pages for doc_ai, seconds for stt/dictate, language-minutes for dubbing."""
    if product == "tts" and model in TTS_INR_PER_1000_CHARS:
        return units / 1000 * TTS_INR_PER_1000_CHARS[model]
    if product == "translate" and model in TRANSLATE_INR_PER_1000_CHARS:
        return units / 1000 * TRANSLATE_INR_PER_1000_CHARS[model]
    if product == "transliterate":
        return units / 1000 * TRANSLITERATE_INR_PER_1000_CHARS
    if product == "doc_ai":
        return units * DOC_AI_PARSE_INR_PER_PAGE
    if product == "dubbing":
        return units * DUBBING_INR_PER_MINUTE
    if product == "stt_batch" and model in STT_INR_PER_MINUTE:
        return units / 60 * STT_INR_PER_MINUTE[model]
    if product == "dictate":
        return units / 60 * DICTATE_INR_PER_MINUTE
    return None


@dataclass(frozen=True)
class UsageEvent:
    """One Sarvam call, for the `ai_usage` table. Never holds text, audio or the key."""

    product: str  # chat | prism | tts | translate | stt_batch | dictate
    model: str
    units: float  # tokens, characters or audio seconds
    unit: str  # tokens | chars | seconds
    cost_inr: float
    latency_seconds: float
    status: str  # "ok" or an error code


UsageSink = Callable[[UsageEvent], None]


def emit(sink: "UsageSink | None", event: UsageEvent) -> None:
    """Send an event to a sink. A broken sink must never break the AI call itself."""
    if sink is None:
        return
    try:
        sink(event)
    except Exception:  # noqa: BLE001
        logging.getLogger("oryva.sarvam").warning("usage sink failed product=%s", event.product)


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
