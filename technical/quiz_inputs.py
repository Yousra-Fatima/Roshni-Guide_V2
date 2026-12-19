"""Quiz state, answer contracts, and draft-vs-applied staleness helpers."""
from __future__ import annotations

import hashlib
import json
from typing import Any

import streamlit as st

DEFAULT_ANSWERS: dict[str, Any] = {
    "is_ke_consumer": True,
    "category": "Home / Apartment",
    "language": "English",
    "domestic_tou": False,
    "protected_rolling_history": False,
    "solar_status": "No solar system",
    "solar_approval_date": None,
    "planning_solar": False,
    "monthly_units": None,  # asked explicitly; no pre-filled guess
    "sanctioned_load_kw": 5.0,
    "outage_hours": 2,
    "night_outage": False,
    "wants_backup": True,
    "roof_suitable": True,
    "mdi_kw": None,
    "power_factor": None,
    # Optional inputs: None means "not provided" and never blocks a result.
    "roof_area_m2": None,
    "usable_roof_percent": 80.0,
    "load_profile": "Mixed daytime and evening use",
    "actual_monthly_bill_pkr": None,
    "units_range": None,          # set when the user picks a range instead of typing units
    "backup_appliances": None,    # None = not asked yet; a list of appliance ids once answered
    "main_appliances": [],        # appliances used a lot, for specific saving tips
}

# Midpoints used when someone does not know their exact units.
UNIT_RANGES: dict[str, int] = {"under_200": 150, "200_400": 300, "400_700": 550, "over_700": 850}

OPTIONAL_NUMERIC_KEYS: tuple[str, ...] = ("roof_area_m2", "actual_monthly_bill_pkr")

# English source text. Roman Urdu lives in ui/i18n.py (QUESTIONS).
QUESTION_META: dict[str, tuple[str, str, str]] = {
    "language": ("Language / Zabaan", "Choose how you would like to read this guide. / Aap kis zabaan mein parhna chahte hain?", "01"),
    "ke": ("Who supplies your electricity?", "This tells us whether K-Electric rates apply to you.", "02"),
    "category": ("What type of connection is it?", "Pick the one that matches your bill.", "03"),
    "roof_suitable": ("Can you put solar panels on your roof?", "Your own or approved roof, with no shade.", "04"),
    "monthly_units": ("How many units did you use last month?", "Use the number from your latest bill.", "05"),
    "outage_hours": ("How long is your longest power cut on a bad day?", "Think of the worst day, in hours.", "06"),
    "night_outage": ("Do power cuts happen in the evening or at night?", "Solar panels make no power at night, so this affects whether you need a battery.", "07"),
    "wants_backup": ("Do you want key appliances to stay on during power cuts?", "This separates saving on your bill from keeping the lights on.", "08"),
    "backup_appliances": ("Which appliances must keep running during a power cut?", "We assume typical numbers, for example 3 fans and 6 LED lights. The more you pick, the bigger (and costlier) a battery needs to be.", "09"),
    "main_appliances": ("Which of these do you use a lot at home?", "Optional. We will suggest specific ways to save on each one you pick.", "10"),
    "load_profile": ("When do you use most of your electricity?", "Optional. Daytime use matches solar panels best.", "09"),
    "roof_area_m2": ("How much roof space can you use?", "Optional. Roughly, in square metres. This limits the panel size.", "10"),
    "actual_monthly_bill_pkr": ("What was your latest monthly bill (PKR)?", "Optional. We use it to check our estimate against your real bill.", "11"),
}

OPTIONAL_QUESTIONS: frozenset[str] = frozenset(
    {"main_appliances", "load_profile", "roof_area_m2", "actual_monthly_bill_pkr"}
)
SKIP_VALUES: dict[str, Any] = {
    "main_appliances": [],
    "load_profile": "Mixed daytime and evening use",
    "roof_area_m2": None,
    "actual_monthly_bill_pkr": None,
}


def initialize_quiz() -> None:
    if "question_index" not in st.session_state:
        st.session_state.question_index = 0
    if "quiz_answers" not in st.session_state:
        st.session_state.quiz_answers = DEFAULT_ANSWERS.copy()
    else:
        for k, v in DEFAULT_ANSWERS.items():
            st.session_state.quiz_answers.setdefault(k, v)
    st.session_state.setdefault("committed_answers", None)
    st.session_state.setdefault("committed_sig", None)
    st.session_state.setdefault("last_decision", None)
    st.session_state.setdefault("edit_mode", False)


def answers() -> dict[str, Any]:
    return st.session_state.quiz_answers


def answer_fingerprint(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def commit_answers(payload: dict[str, Any]) -> str:
    snapshot = dict(payload)
    sig = answer_fingerprint(snapshot)
    st.session_state.committed_answers = snapshot
    st.session_state.committed_sig = sig
    return sig


def is_result_stale(current_payload: dict[str, Any]) -> bool:
    committed_sig = st.session_state.get("committed_sig")
    if not committed_sig:
        return False
    return answer_fingerprint(current_payload) != committed_sig


def visible_questions(current_answers: dict[str, Any]) -> list[str]:
    steps = ["language", "ke", "category"]
    if current_answers.get("category") == "Home / Apartment":
        steps += ["roof_suitable", "monthly_units", "outage_hours", "night_outage", "wants_backup"]
        if current_answers.get("wants_backup", True):
            steps.append("backup_appliances")
        # Optional questions come last so the core path stays short.
        steps.append("main_appliances")
        steps.append("load_profile")
        if current_answers.get("roof_suitable", True):
            steps.append("roof_area_m2")
        steps.append("actual_monthly_bill_pkr")
    return steps


def clean_optional(payload: dict[str, Any]) -> dict[str, Any]:
    """Turn 0, blank, or negative optional numbers into None (not provided)."""
    cleaned = dict(payload)
    for key in OPTIONAL_NUMERIC_KEYS:
        value = cleaned.get(key)
        try:
            cleaned[key] = float(value) if value not in (None, "") and float(value) > 0 else None
        except (TypeError, ValueError):
            cleaned[key] = None
    return cleaned


def start_fresh() -> None:
    language = st.session_state.get("quiz_answers", {}).get("language", "English")
    st.session_state.quiz_answers = {**DEFAULT_ANSWERS, "language": language}
    st.session_state.question_index = 0
    st.session_state.committed_answers = None
    st.session_state.committed_sig = None
    st.session_state.last_decision = None
    st.session_state.edit_mode = False


def begin_edit(question_id: str, steps: list[str]) -> None:
    """Jump from the results page to one answer. The result is recalculated afterwards."""
    st.session_state.question_index = steps.index(question_id)
    st.session_state.edit_mode = True
    st.session_state.last_decision = None
    st.session_state.committed_sig = None


def end_edit() -> None:
    st.session_state.edit_mode = False
