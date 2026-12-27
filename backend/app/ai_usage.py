"""Stores Sarvam usage in `ai_usage` and enforces the per-user daily budget (ADR-008).

The Sarvam clients emit a `UsageEvent` after every call. `UsageRecorder` is the sink: it writes one row
using its own short database session, for the user bound to the current request with `bind_user`.
Rows hold product, model, units, cost, latency and status only. Never text, audio or the key.
"""

from __future__ import annotations

import contextvars
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .ai.sarvam.usage import UsageEvent
from .models import AIUsage, utcnow

_current_user: contextvars.ContextVar[str | None] = contextvars.ContextVar("oryva_ai_user", default=None)


def bind_user(user_id: str | None) -> None:
    """Attribute the AI calls made in this request (and its thread-pool calls) to `user_id`."""
    _current_user.set(user_id)


class BudgetExceededError(Exception):
    def __init__(self, spent: float, budget: float) -> None:
        super().__init__("daily AI budget reached")
        self.spent = spent
        self.budget = budget


class UsageRecorder:
    def __init__(self, session_factory: Callable[[], Session], clock: Callable[[], datetime] = utcnow) -> None:
        self._factory = session_factory
        self._clock = clock

    def __call__(self, event: UsageEvent) -> None:
        with self._factory() as db:
            db.add(
                AIUsage(
                    user_id=_current_user.get(),
                    product=event.product,
                    model=event.model[:64],
                    units=float(event.units),
                    unit=event.unit,
                    cost_inr=round(float(event.cost_inr), 6),
                    latency_ms=int(event.latency_seconds * 1000),
                    status=event.status[:32],
                    created_at=self._clock(),
                )
            )
            db.commit()


def day_start(now: datetime) -> datetime:
    now = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


def spent_today(db: Session, user_id: str, now: datetime) -> float:
    start = day_start(now)
    total = db.scalar(
        select(func.coalesce(func.sum(AIUsage.cost_inr), 0.0)).where(
            AIUsage.user_id == user_id, AIUsage.created_at >= start, AIUsage.created_at < start + timedelta(days=1)
        )
    )
    return float(total or 0.0)


def require_budget(db: Session, user_id: str, budget_inr: float, now: datetime, estimate_inr: float = 0.0) -> None:
    """Raise BudgetExceededError if this user has spent, or would spend, more than the daily budget."""
    spent = spent_today(db, user_id, now)
    if spent + estimate_inr > budget_inr:
        raise BudgetExceededError(spent, budget_inr)


def usage_summary(db: Session, user_id: str, now: datetime) -> dict:
    start = day_start(now)
    rows = db.execute(
        select(AIUsage.product, func.count(), func.sum(AIUsage.cost_inr))
        .where(AIUsage.user_id == user_id, AIUsage.created_at >= start)
        .group_by(AIUsage.product)
    ).all()
    return {
        "since": start.isoformat(),
        "by_product": {p: {"calls": n, "cost_inr": round(float(c or 0), 4)} for p, n, c in rows},
        "spent_inr": round(sum(float(c or 0) for _, _, c in rows), 4),
    }
