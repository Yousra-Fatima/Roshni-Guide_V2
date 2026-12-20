"""Quiz answer defaults and fingerprinting (pure Python, no Streamlit)."""
from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

from core.enums import Category, Language, SolarStatus

_DEFAULTS: dict[str, Any] = {
    "language": Language.EN,
    "is_ke_consumer": True,
    "category": Category.HOME,
    "solar_status": SolarStatus.NONE,
    "solar_approval_date": None,
    "monthly_units": 250,
    "protected_6mo": None,  # True/False once asked; None = unknown
    "sanctioned_load_kw": None,  # no default: blank = unknown
    "outage_hours": 2,
    "night_outage": False,
    "wants_backup": True,
    "roof_suitable": True,
    "actual_monthly_bill_pkr": None,
    "custom_loads": [],
    "essential_appliances": {"LED Bulb": 4, "Ceiling Fan": 3, "Wi-Fi Router": 1, "Refrigerator": 1},
}


def default_answers() -> dict[str, Any]:
    """A fresh deep copy, so nested dicts/lists are never shared between sessions."""
    return copy.deepcopy(_DEFAULTS)


def answer_fingerprint(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
