"""Deterministic monthly bill estimate from source-dated slab data (estimate only).

Returns None, never a guess, when verified slabs are not configured.
"""
from __future__ import annotations

from typing import Any

from commercial.adjustments import adjustment_per_kwh

# Homes with this sanctioned load or more are asked about a ToU meter (KE fits
# peak/off-peak meters on larger domestic connections). Below it, ToU answers are ignored.
HOME_TOU_MIN_LOAD_KW = 5.0


def _band_rates(slabs: list[dict[str, Any]]) -> list[tuple[float | None, float]]:
    rows: list[tuple[float | None, float]] = []
    for row in slabs:
        upto = row.get("upto_kwh")
        rows.append((None if upto is None else float(upto), float(row["rate_pkr_kwh"])))
    rows.sort(key=lambda r: float("inf") if r[0] is None else r[0])
    return rows


def select_slab_table(
    units_kwh: float,
    cfg: dict[str, Any],
    *,
    protected: bool = False,
    sanctioned_load_kw: float | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Pick which residential slab table applies (NEPRA Annex-C, A-1 Non-ToU).

    - "lifeline":    sanctioned load up to 1 kW (single phase) and use up to 100 units.
    - "protected":   user says all of the last 6 bills were 200 units or less,
                     and this month is also 200 units or less.
    - "unprotected": everyone else (the general residential slabs).
    Falls back to the unprotected table if a table is missing from the config.
    """
    lifeline_max = float(cfg.get("lifeline_unit_threshold", 100))
    protected_max = float(cfg.get("protected_unit_threshold", 200))
    lifeline = cfg.get("lifeline_slabs") or []
    if (
        lifeline
        and sanctioned_load_kw is not None
        and float(sanctioned_load_kw) <= float(cfg.get("lifeline_max_load_kw", 1.0))
        and units_kwh <= lifeline_max
    ):
        return "lifeline", lifeline
    prot = cfg.get("protected_slabs") or []
    if protected and prot and units_kwh <= protected_max:
        return "protected", prot
    return "unprotected", cfg.get("residential_slabs") or []


def fixed_charge_per_kw(
    units_kwh: float,
    cfg: dict[str, Any],
    *,
    protected: bool = False,
    sanctioned_load_kw: float | None = None,
) -> float | None:
    """Fixed charge (Rs per kW of sanctioned load per month) for the slab this
    month falls in. Multiply by sanctioned load to get the monthly fixed charge."""
    _, slabs = select_slab_table(units_kwh, cfg, protected=protected, sanctioned_load_kw=sanctioned_load_kw)
    for row in sorted(slabs, key=lambda r: float("inf") if r.get("upto_kwh") is None else r["upto_kwh"]):
        upto = row.get("upto_kwh")
        if upto is None or units_kwh <= float(upto):
            value = row.get("fixed_pkr_per_kw_month")
            return float(value) if value else None
    return None


def energy_charge_pkr(
    units_kwh: float,
    cfg: dict[str, Any],
    *,
    protected: bool = False,
    sanctioned_load_kw: float | None = None,
) -> float | None:
    """Energy charge for one month. 'progressive' bills each band at its own rate;
    'single_rate' bills every unit at the rate of the band the total falls in.
    The slab table (lifeline, protected or unprotected) is chosen first."""
    _, slabs = select_slab_table(
        units_kwh, cfg, protected=protected, sanctioned_load_kw=sanctioned_load_kw
    )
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
    protected: bool = False,
    sanctioned_load_kw: float | None = None,
    peak_units: float | None = None,
    off_peak_units: float | None = None,
    prepaid: bool = False,
) -> float | None:
    """Energy + fixed charge, plus duty and GST as a simple additive approximation.

    With peak_units and off_peak_units (a home with a ToU meter) the slabs are not
    used: Annex-C peak and off-peak rates apply instead, and the fixed charge is
    Rs/kW on 50% of sanctioned load (Annex-C Note 2; MDI is not asked).

    Real bills also carry fuel and quarterly adjustments, so a gap against an actual
    bill is expected and is what the reconciliation tolerance is for.
    """
    if peak_units is not None and off_peak_units is not None:
        return home_tou_bill_pkr(
            peak_units, off_peak_units, cfg, category,
            sanctioned_load_kw=sanctioned_load_kw, include_taxes=include_taxes, prepaid=prepaid,
        )
    if units_kwh is None:
        return None
    energy = energy_charge_pkr(
        float(units_kwh), cfg, protected=protected, sanctioned_load_kw=sanctioned_load_kw
    )
    if energy is None:
        return None
    subtotal = energy + float(cfg.get("residential_fixed_charge_pkr") or 0.0)
    # Fuel and quarterly adjustments (Rs per unit), unless this group is exempt.
    table, _ = select_slab_table(
        float(units_kwh), cfg, protected=protected, sanctioned_load_kw=sanctioned_load_kw
    )
    subtotal += float(units_kwh) * adjustment_per_kwh(cfg, table, prepaid=prepaid)
    # Fixed charge per kW of sanctioned load (Annex-C Note 1, Non-ToU homes).
    # Added only when the load is known; lifeline rows have no fixed charge.
    if sanctioned_load_kw:
        rate = fixed_charge_per_kw(
            float(units_kwh), cfg, protected=protected, sanctioned_load_kw=sanctioned_load_kw
        )
        if rate:
            subtotal += rate * float(sanctioned_load_kw)
    if include_taxes:
        duty = float((cfg.get("electricity_duty_rate") or {}).get(category, 0.0))
        subtotal *= 1.0 + duty + float(cfg.get("gst_rate") or 0.0)
    return round(subtotal, 2)


def home_tou_bill_pkr(
    peak_units: float,
    off_peak_units: float,
    cfg: dict[str, Any],
    category: str = "Home / Apartment",
    *,
    sanctioned_load_kw: float | None = None,
    include_taxes: bool = True,
    prepaid: bool = False,
) -> float | None:
    """Home with a ToU (peak/off-peak) meter, from NEPRA Annex-C A-1 Time of Use."""
    tou = cfg.get("residential_tou") or {}
    if not tou or (peak_units or 0) + (off_peak_units or 0) <= 0:
        return None
    energy = float(peak_units) * tou["peak_rate_pkr_kwh"] + float(off_peak_units) * tou["off_peak_rate_pkr_kwh"]
    subtotal = energy + (float(peak_units) + float(off_peak_units)) * adjustment_per_kwh(cfg, "tou", prepaid=prepaid)
    if sanctioned_load_kw:
        # Note 2: 50% of sanctioned load or MDI, whichever is higher. MDI is not asked,
        # so 50% of sanctioned load is used (the SRO's own rule when MDI is not available).
        ratio = float(cfg.get("domestic_tou_mdi_floor_ratio", 0.5))
        subtotal += float(tou.get("fixed_pkr_per_kw_month", 0.0)) * ratio * float(sanctioned_load_kw)
    if include_taxes:
        duty = float((cfg.get("electricity_duty_rate") or {}).get(category, 0.0))
        subtotal *= 1.0 + duty + float(cfg.get("gst_rate") or 0.0)
    return round(subtotal, 2)
