"""Appliance level advice: bill saving tips and the must-have load for battery sizing.

Pure Python and deterministic. All figures come from data/appliance_database.json,
which holds typical ballpark values (not measurements). Wording lives in ui/i18n.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Iterable

from technical.load_calculations import APPLIANCE_DB_PATH, CriticalAppliance, load_appliance_database

DAYS_PER_MONTH = 30
# Appliances cannot use more than this share of the real bill, whatever the typical figures say.
MAX_SHARE_OF_USAGE = 0.85
MAX_TIPS = 5


@dataclass(frozen=True)
class ApplianceTip:
    appliance_id: str
    typical_units: int   # about how many units a month this uses in your home
    saving_units: int    # about how many units a month the tip could save


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, dict[str, Any]]:
    data = load_appliance_database(APPLIANCE_DB_PATH)
    return {item["id"]: item for item in data["appliances"]}


def savings_options() -> list[str]:
    return [i for i, e in load_catalog().items() if e.get("savings_option")]


def backup_options() -> list[str]:
    return [i for i, e in load_catalog().items() if e.get("backup_option")]


def default_backup_ids() -> list[str]:
    return [i for i, e in load_catalog().items() if e.get("backup_option") and e.get("backup_default")]


def default_quantity(appliance_id: str) -> int:
    return int(load_catalog()[appliance_id].get("default_quantity", 1))


def typical_monthly_units(entry: dict[str, Any]) -> float:
    kwh_per_day = (
        float(entry["watts"])
        * int(entry.get("default_quantity", 1))
        * float(entry.get("default_hours", 0))
        * float(entry.get("duty_percent", 100)) / 100.0
        / 1000.0
    )
    return kwh_per_day * DAYS_PER_MONTH


def _round_units(value: float) -> int:
    return int(round(value / 5.0) * 5) if value >= 10 else int(round(value))


def build_critical_appliances(selected_ids: Iterable[str]) -> list[CriticalAppliance]:
    """Must-have appliances for battery sizing, using typical quantities and coincidence."""
    catalog = load_catalog()
    items = []
    for appliance_id in selected_ids:
        entry = catalog.get(appliance_id)
        if not entry or not entry.get("backup_option"):
            continue
        items.append(
            CriticalAppliance(
                name=entry["name"],
                running_watts=float(entry["watts"]),
                quantity=int(entry.get("default_quantity", 1)),
                surge_watts=float(entry.get("surge_watts", entry["watts"])),
                simultaneous_use_percent=float(entry.get("simultaneous_use_percent", 100)),
            )
        )
    return items


def rank_savings(
    selected_ids: Iterable[str],
    monthly_units: float | None = None,
    *,
    max_tips: int = MAX_TIPS,
) -> list[ApplianceTip]:
    """Biggest saving first. If the typical figures add up to more than the user's real
    usage, they are scaled down so the advice never claims more than the bill contains."""
    catalog = load_catalog()
    rows = []
    for appliance_id in dict.fromkeys(selected_ids):  # keep order, drop duplicates
        entry = catalog.get(appliance_id)
        if not entry or not entry.get("savings_option"):
            continue
        typical = typical_monthly_units(entry)
        rows.append((appliance_id, typical, typical * float(entry.get("typical_savings_percent", 0)) / 100.0))
    if not rows:
        return []
    scale = 1.0
    total_typical = sum(r[1] for r in rows)
    if monthly_units and monthly_units > 0 and total_typical > monthly_units * MAX_SHARE_OF_USAGE:
        scale = (monthly_units * MAX_SHARE_OF_USAGE) / total_typical
    tips = [
        ApplianceTip(i, _round_units(typical * scale), _round_units(saving * scale))
        for i, typical, saving in rows
    ]
    tips = [tip for tip in tips if tip.saving_units > 0]
    tips.sort(key=lambda tip: (-tip.saving_units, tip.appliance_id))
    return tips[:max_tips]
