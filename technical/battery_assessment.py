"""Preliminary battery backup sizing for essential household loads."""
from __future__ import annotations


def nominal_battery_kwh(
    critical_load_kw: float,
    backup_hours: float,
    usable_dod: float = 0.80,
    roundtrip_efficiency: float = 0.90,
) -> float:
    if critical_load_kw <= 0 or backup_hours <= 0:
        return 0.0
    denom = max(0.1, usable_dod * roundtrip_efficiency)
    return round((critical_load_kw * backup_hours) / denom, 2)
