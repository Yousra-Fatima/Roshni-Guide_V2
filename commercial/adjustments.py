"""Fuel charges adjustment (FCA) and quarterly adjustment, in Rs per unit.

The team updates both monthly in tariff_data.json ("adjustments" block).
A value of null means "not known": nothing is added and the app says so.
Both are added to the energy charge before electricity duty and GST, like on a bill.
"""
from __future__ import annotations

from typing import Any


def adjustment_values(cfg: dict[str, Any]) -> tuple[float | None, float | None]:
    """(FCA, quarterly) in Rs per unit, each None when not filled in."""
    adj = cfg.get("adjustments") or {}
    fca, qtr = adj.get("fca_pkr_per_kwh"), adj.get("quarterly_pkr_per_kwh")
    return (None if fca is None else float(fca), None if qtr is None else float(qtr))


def applied_adjustments(
    cfg: dict[str, Any], table: str, *, prepaid: bool = False
) -> tuple[float | None, float | None]:
    """(FCA, quarterly) that apply to this consumer group. 0.0 when the group is
    exempt under that decision, None when the value is not filled in.
    Each decision has its own exempt list (fca_exempt_tables, quarterly_exempt_tables)."""
    adj = cfg.get("adjustments") or {}
    fca, qtr = adjustment_values(cfg)
    old = adj.get("exempt_tables")  # older single list, used if the new ones are missing
    fca_ex = adj.get("fca_exempt_tables", old) or []
    qtr_ex = adj.get("quarterly_exempt_tables", old) or []
    if fca is not None and table in fca_ex:
        fca = 0.0
    if qtr is not None and table in qtr_ex:
        qtr = 0.0
    # S.R.O. 2356(I)/2026: the quarterly adjustment does not apply to prepaid consumers.
    if qtr is not None and prepaid and not (cfg.get("prepaid") or {}).get("quarterly_applies", False):
        qtr = 0.0
    return fca, qtr


def adjustment_per_kwh(cfg: dict[str, Any], table: str, *, prepaid: bool = False) -> float:
    """Total Rs per unit to add for this consumer group (0 if exempt or not filled in)."""
    fca, qtr = applied_adjustments(cfg, table, prepaid=prepaid)
    return (fca or 0.0) + (qtr or 0.0)


def incremental_adjustment_per_kwh(cfg: dict[str, Any]) -> float:
    """Adjustment on incremental package units (S.R.O. 2100(I)/2026 para 1.3):
    positive FCA only; no quarterly adjustment, no negative FCA."""
    icp = cfg.get("incremental_package") or {}
    fca, qtr = adjustment_values(cfg)
    total = 0.0
    if fca is not None and fca > 0 and icp.get("positive_fca_applies", True):
        total += fca
    if qtr is not None and icp.get("quarterly_applies", False):
        total += qtr
    return total


def adjustments_complete(cfg: dict[str, Any]) -> bool:
    fca, qtr = adjustment_values(cfg)
    return fca is not None and qtr is not None
