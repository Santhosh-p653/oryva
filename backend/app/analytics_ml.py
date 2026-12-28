"""Lightweight ML & statistical reading analytics (pure Python stdlib, zero heavy deps).

No PyTorch, no GPU, no extra package install: runs in <1 ms on a 1 GB Lightsail instance.
Models included:
- Exponential Moving Average (EMA) smoothed reading speed
- Ordinary Least Squares (OLS) linear regression trend & next-session WPM prediction
- Z-score / absolute outlier detection (> 1,000 WPM or |z| > 2.5)
- Rule-based pace & mode recommendation from accuracy, slope, and speed consistency
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

MAX_REALISTIC_WPM = 1000.0
EMA_ALPHA = 0.35


@dataclass(frozen=True)
class ReadingPoint:
    id: str
    title: str
    language: str
    finished_at: str
    wpm: float
    active_ms: int
    words_read: int
    accuracy: float | None = None
    effective_wpm: float | None = None


def _ema(values: list[float], alpha: float = EMA_ALPHA) -> list[float]:
    if not values:
        return []
    out = [values[0]]
    for v in values[1:]:
        out.append(alpha * v + (1.0 - alpha) * out[-1])
    return out


def _ols_regression(values: list[float]) -> tuple[float, float, float]:
    """Return `(slope, intercept, r_squared)` over index x = 0..n-1."""
    n = len(values)
    if n < 2:
        return 0.0, (values[0] if values else 0.0), 0.0
    xs = [float(i) for i in range(n)]
    mean_x = sum(xs) / n
    mean_y = sum(values) / n
    ss_xx = sum((x - mean_x) ** 2 for x in xs)
    if ss_xx == 0:
        return 0.0, mean_y, 0.0
    ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, values))
    slope = ss_xy / ss_xx
    intercept = mean_y - slope * mean_x
    ss_tot = sum((y - mean_y) ** 2 for y in values)
    ss_res = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs, values))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    return slope, intercept, max(0.0, min(1.0, r2))


def _outlier_flags(values: list[float]) -> list[bool]:
    if not values:
        return []
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    std = math.sqrt(variance)
    flags: list[bool] = []
    for v in values:
        too_fast = v > MAX_REALISTIC_WPM
        z_outlier = len(values) >= 4 and std > 0 and abs((v - mean) / std) > 2.5
        flags.append(too_fast or z_outlier)
    return flags


def analyze_readings(points: list[ReadingPoint]) -> dict[str, Any]:
    """Compute trend, smoothed WPM, outliers, quiz metrics, and next-step recommendation."""
    if not points:
        return {
            "total_sessions": 0,
            "total_words_read": 0,
            "total_active_minutes": 0.0,
            "outliers_flagged": 0,
            "trend_slope_wpm": 0.0,
            "trend_r2": 0.0,
            "predicted_next_wpm": None,
            "smoothed_latest_wpm": None,
            "mean_accuracy": None,
            "best_effective_wpm": None,
            "recommendation": "Finish your first reading passage to unlock personalized speed and comprehension insights.",
            "series": [],
        }

    raw_wpms = [p.wpm for p in points]
    flags = _outlier_flags(raw_wpms)
    clean_wpms = [p.wpm for p, is_out in zip(points, flags) if not is_out]
    ema_series = _ema(clean_wpms) if clean_wpms else []
    slope, intercept, r2 = _ols_regression(clean_wpms)
    predicted = round(max(40.0, min(MAX_REALISTIC_WPM, slope * len(clean_wpms) + intercept)), 1) if clean_wpms else None
    smoothed_latest = round(ema_series[-1], 1) if ema_series else None

    accuracies = [p.accuracy for p in points if p.accuracy is not None]
    eff_wpms = [p.effective_wpm for p, is_out in zip(points, flags) if p.effective_wpm is not None and not is_out]
    mean_acc = round(sum(accuracies) / len(accuracies), 4) if accuracies else None
    best_eff = round(max(eff_wpms), 1) if eff_wpms else None

    # Build chart-ready series matching chronological order (last 12 sessions).
    clean_idx = 0
    series: list[dict[str, Any]] = []
    for p, is_out in zip(points, flags):
        ema_val: float | None = None
        if not is_out and clean_idx < len(ema_series):
            ema_val = round(ema_series[clean_idx], 1)
            clean_idx += 1
        series.append(
            {
                "id": p.id,
                "title": p.title,
                "language": p.language,
                "finished_at": p.finished_at,
                "wpm": round(p.wpm, 1),
                "ema_wpm": ema_val,
                "accuracy": round(p.accuracy, 4) if p.accuracy is not None else None,
                "effective_wpm": round(p.effective_wpm, 1) if p.effective_wpm is not None else None,
                "is_outlier": is_out,
            }
        )

    # Clear, friendly recommendation for kids, adults, and seniors alike.
    if mean_acc is not None and mean_acc < 0.65:
        recommendation = (
            "Slow down by 10–15 WPM for your next two passages so comprehension climbs above 75% first."
        )
    elif slope > 3.0 and (mean_acc is None or mean_acc >= 0.75):
        next_pace = int(round((smoothed_latest or 200) + 10, -1))
        recommendation = (
            f"Great steady growth (+{slope:.1f} WPM/session)! Try raising your comfortable pace toward {next_pace} WPM."
        )
    elif mean_acc is not None and mean_acc >= 0.85 and smoothed_latest is not None:
        next_pace = int(round(smoothed_latest + 15, -1))
        recommendation = (
            f"Strong comprehension ({round(mean_acc * 100)}%). Try a short RSVP practice at {next_pace} WPM."
        )
    elif len(clean_wpms) < 3:
        recommendation = "Complete 3 calibration passages at your natural pace to sharpen your trend prediction."
    else:
        recommendation = "Keep building consistency with one short passage or a daily newspaper article each day."

    return {
        "total_sessions": len(points),
        "total_words_read": sum(p.words_read for p in points),
        "total_active_minutes": round(sum(p.active_ms for p in points) / 60000.0, 1),
        "outliers_flagged": sum(flags),
        "trend_slope_wpm": round(slope, 2),
        "trend_r2": round(r2, 3),
        "predicted_next_wpm": predicted,
        "smoothed_latest_wpm": smoothed_latest,
        "mean_accuracy": mean_acc,
        "best_effective_wpm": best_eff,
        "recommendation": recommendation,
        "series": series[-12:],
    }
