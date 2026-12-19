"""Household load, daily energy, and outage-demand helpers."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

APPLIANCE_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "appliance_database.json"


def load_appliance_database(path: str | Path = APPLIANCE_DB_PATH) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def average_daily_kwh(monthly_units: float | int | None, days: int = 30) -> float:
    if monthly_units is None or days <= 0:
        return 0.0
    return max(0.0, float(monthly_units)) / float(days)


def appliance_daily_kwh(watts: float, quantity: int, hours_per_day: float) -> float:
    return max(0.0, watts) * max(0, int(quantity)) * max(0.0, hours_per_day) / 1000.0


def coincident_peak_kw(loads_watts: list[float], diversity_factor: float = 0.8) -> float:
    total_kw = sum(max(0.0, w) for w in loads_watts) / 1000.0
    return round(total_kw * diversity_factor, 3)
