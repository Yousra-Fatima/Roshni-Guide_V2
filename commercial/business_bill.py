"""Shop and factory bill estimate from NEPRA S.R.O. 279(I)/2026 Annex-C (estimate only).

What this covers:
- The user picks their tariff category from their bill: A-2 commercial
  (below 5 kW, or 5 kW and above) or B-1 to B-5 industrial.
- Energy charge: one flat rate for A-2 small and B-1; peak and off-peak
  rates (Time of Use) for A-2 large and B-2 to B-5, split by the user's peak share.
- Fixed charge: per connection (A-2 small, B-1) or per kW of sanctioned load.
- Electricity duty and GST from tariff_data.json.

What it does NOT cover (said to the user in the results): MDI based fixed
charges (we use full sanctioned load, the upper end) and power factor penalties.
Fuel and quarterly adjustments are added when the team has filled them in.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from commercial.adjustments import adjustment_per_kwh, incremental_adjustment_per_kwh

SHOP = "Shop / Office (Commercial)"
FACTORY = "Factory / Warehouse (Industrial)"

# Tariff categories the user can pick in the quiz (as printed on the bill).
SHOP_TARIFFS: tuple[str, ...] = ("A2_small", "A2_large")
FACTORY_TARIFFS: tuple[str, ...] = ("B-1", "B-2", "B-3", "B-4", "B-5")


@dataclass
class BusinessBill:
    code: str                 # tariff name shown to the user, e.g. "B-2 (400 V, up to 500 kW, ToU)"
    is_tou: bool              # True when peak and off-peak rates apply
    energy_pkr: float
    fixed_pkr: float
    total_pkr: float          # energy + fixed + duty + GST
    flat_rate: float | None   # one rate all day (non ToU)
    peak_rate: float | None
    off_peak_rate: float | None
    fixed_per_kw: bool        # True when the fixed charge scales with kW


# Tariffs where Annex-C lists both a flat rate and peak/off-peak rates, so the
# meter type decides which one applies. A-2 below 5 kW is flat only; B-5 has no
# flat rate in Annex-C, so it is ToU only.
TOU_OPTIONAL: tuple[str, ...] = ("A2_large", "B-1", "B-2", "B-3", "B-4")
TOU_ONLY: tuple[str, ...] = ("B-5",)


def valid_tariffs(category: str) -> tuple[str, ...]:
    """Tariff codes the user may pick for this category."""
    return SHOP_TARIFFS if category == SHOP else FACTORY_TARIFFS if category == FACTORY else ()


def tariff_is_tou(tariff: str | None, has_tou_meter: bool | None) -> bool:
    if tariff in TOU_ONLY:
        return True
    if tariff in TOU_OPTIONAL:
        return bool(has_tou_meter)
    return False


def pick_business_tariff(
    category: str, tariff: str | None, cfg: dict[str, Any], *, has_tou_meter: bool | None = None
) -> dict[str, Any] | None:
    """Return the Annex-C row for the tariff the user picked, or None if unknown."""
    tou = tariff_is_tou(tariff, has_tou_meter)
    if category == SHOP and tariff in SHOP_TARIFFS:
        com = cfg.get("commercial_tariff") or {}
        key = "small" if tariff == "A2_small" else "large"
        return {**com[key], "tou": tou} if key in com else None
    if category == FACTORY and tariff in FACTORY_TARIFFS:
        ind = cfg.get("industrial_tariff") or {}
        return {**ind[tariff], "tou": tou} if tariff in ind else None
    return None


def estimate_business_bill(
    units_kwh: float,
    category: str,
    load_kw: float,
    cfg: dict[str, Any],
    *,
    tariff: str | None = None,
    has_tou_meter: bool | None = None,
    peak_units: float | None = None,
    off_peak_units: float | None = None,
    include_taxes: bool = True,
    prepaid: bool = False,
    incremental_units: float = 0.0,
) -> BusinessBill | None:
    """Monthly bill for a shop or factory. None if units, the tariff or (for ToU)
    the peak and off-peak units from the bill are missing."""
    row = pick_business_tariff(category, tariff, cfg, has_tou_meter=has_tou_meter)
    if row is None:
        return None
    if row["tou"] and peak_units is not None and off_peak_units is not None:
        # The ToU bill's peak + off-peak units are the month's units, so energy and
        # per-unit adjustments always use the same total.
        units_kwh = float(peak_units) + float(off_peak_units)
    if not units_kwh or units_kwh <= 0:
        return None
    # Incremental consumption package (S.R.O. 2100(I)/2026): units the bill shows under
    # the package are charged at the package rate, the rest at the normal tariff.
    icp = cfg.get("incremental_package") or {}
    inc = 0.0
    if category in (icp.get("categories") or []) and icp.get("rate_pkr_kwh"):
        inc = min(max(float(incremental_units or 0.0), 0.0), float(units_kwh))
    normal_share = (units_kwh - inc) / units_kwh
    if row["tou"]:
        # Exact peak and off-peak units, copied from the bill. No guessed split.
        if peak_units is None or off_peak_units is None:
            return None
        energy = normal_share * (
            float(peak_units) * row["peak_rate_pkr_kwh"] + float(off_peak_units) * row["off_peak_rate_pkr_kwh"]
        )
    else:
        energy = (units_kwh - inc) * row["rate_pkr_kwh"]
    if inc:
        energy += inc * float(icp["rate_pkr_kwh"])
    per_kw = "fixed_pkr_per_kw_month" in row
    fixed = row["fixed_pkr_per_kw_month"] * load_kw if per_kw else float(row["fixed_pkr_per_connection_month"])
    # Fuel and quarterly adjustments (Rs per unit), added before duty and GST.
    # Package units: positive FCA only, no quarterly adjustment (S.R.O. 2100 para 1.3).
    total = (
        energy
        + fixed
        + (units_kwh - inc) * adjustment_per_kwh(cfg, "business", prepaid=prepaid)
        + inc * incremental_adjustment_per_kwh(cfg)
    )
    if include_taxes:
        duty = float((cfg.get("electricity_duty_rate") or {}).get(category, 0.0))
        total *= 1.0 + duty + float(cfg.get("gst_rate") or 0.0)
    # Name shown to the user, e.g. "B-1 (400/230 V, small, ToU)" when ToU rates apply.
    code = row["code"][:-1] + ", ToU)" if row["tou"] and row["code"].endswith(")") else row["code"]
    return BusinessBill(
        code=code,
        is_tou=row["tou"],
        energy_pkr=round(energy, 2),
        fixed_pkr=round(fixed, 2),
        total_pkr=round(total, 2),
        flat_rate=None if row["tou"] else row["rate_pkr_kwh"],
        peak_rate=row.get("peak_rate_pkr_kwh") if row["tou"] else None,
        off_peak_rate=row.get("off_peak_rate_pkr_kwh") if row["tou"] else None,
        fixed_per_kw=per_kw,
    )
