"""Deterministic monthly bill estimate from source-dated slab data (estimate only).

Returns None, never a guess, when verified slabs are not configured.
"""
from __future__ import annotations

from typing import Any


def _band_rates(slabs: list[dict[str, Any]]) -> list[tuple[float | None, float]]:
    rows: list[tuple[float | None, float]] = []
    for row in slabs:
        upto = row.get("upto_kwh")
        rows.append((None if upto is None else float(upto), float(row["rate_pkr_kwh"])))
    rows.sort(key=lambda r: float("inf") if r[0] is None else r[0])
    return rows


def energy_charge_pkr(units_kwh: float, cfg: dict[str, Any]) -> float | None:
    """Energy charge for one month. 'progressive' bills each band at its own rate;
    'single_rate' bills every unit at the rate of the band the total falls in."""
    slabs = cfg.get("residential_slabs") or []
    if not slabs or units_kwh <= 0:
        return None
    rows = _band_rates(slabs)
    if cfg.get("slab_mode", "progressive") == "single_rate":
        for upto, rate in rows:
            if upto is None or units_kwh <= upto:
                return round(units_kwh * rate, 2)
        return None
    total, previous = 0.0, 0.0
    for upto, rate in rows:
        ceiling = units_kwh if upto is None else min(units_kwh, upto)
        if ceiling > previous:
            total += (ceiling - previous) * rate
            previous = ceiling
        if upto is None or units_kwh <= upto:
            break
    return round(total, 2)


def estimate_monthly_bill_pkr(
    units_kwh: float | int | None,
    cfg: dict[str, Any],
    category: str = "Home / Apartment",
    *,
    include_taxes: bool = True,
) -> float | None:
    """Energy + fixed charge, plus duty and GST as a simple additive approximation.

    Real bills also carry fuel and quarterly adjustments, so a gap against an actual
    bill is expected and is what the reconciliation tolerance is for.
    """
    if units_kwh is None:
        return None
    energy = energy_charge_pkr(float(units_kwh), cfg)
    if energy is None:
        return None
    subtotal = energy + float(cfg.get("residential_fixed_charge_pkr") or 0.0)
    if include_taxes:
        duty = float((cfg.get("electricity_duty_rate") or {}).get(category, 0.0))
        subtotal *= 1.0 + duty + float(cfg.get("gst_rate") or 0.0)
    return round(subtotal, 2)
