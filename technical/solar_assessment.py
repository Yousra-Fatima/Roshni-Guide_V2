"""Preliminary solar PV sizing and policy/cutoff checks."""
from __future__ import annotations

from datetime import date


def preliminary_pv_kw(
    daily_kwh: float,
    peak_sun_hours: float = 4.5,
    derate_factor: float = 0.78,
    offset_ratio: float = 0.8,
) -> float:
    effective_yield = max(0.1, peak_sun_hours * derate_factor)
    target_kwh = max(0.0, daily_kwh) * max(0.0, min(1.0, offset_ratio))
    return round(target_kwh / effective_yield, 2)


def is_after_cutoff(approval_date: date | str | None, cutoff_iso: str) -> bool | None:
    if not approval_date:
        return None
    parsed = approval_date if isinstance(approval_date, date) else date.fromisoformat(str(approval_date))
    cutoff = date.fromisoformat(cutoff_iso)
    return parsed >= cutoff
