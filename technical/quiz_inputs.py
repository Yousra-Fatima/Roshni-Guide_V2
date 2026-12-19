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
    "monthly_units": 250,
    "sanctioned_load_kw": 5.0,
    "outage_hours": 2,
    "night_outage": False,
    "wants_backup": True,
    "roof_suitable": True,
    "mdi_kw": None,
    "power_factor": None,
}

QUESTION_META: dict[str, tuple[str, str, str]] = {
    "ke": ("Electricity provider", "Helps determine whether K-Electric tariff assumptions apply.", "01"),
    "category": ("Connection category", "Choose the option that matches your bill.", "02"),
    "language": ("Summary language", "Applies to your optional plain-language recap.", "03"),
    "roof_suitable": ("Roof & permission status", "Owned or approved, unshaded roof space for solar screening.", "04"),
    "monthly_units": ("Monthly electricity usage (kWh)", "Approximate monthly units from your latest bill.", "05"),
    "outage_hours": ("Worst-case outage duration (hours)", "Typical upper-end outage hours on a difficult day.", "06"),
    "night_outage": ("Do outages happen at night or evening?", "Panels do not generate at night; affects battery need.", "07"),
    "wants_backup": ("Do you want backup during outages?", "Separates bill savings from continuity needs.", "08"),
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
    steps = ["ke", "category", "language"]
    if current_answers.get("category") == "Home / Apartment":
        steps += ["roof_suitable", "monthly_units", "outage_hours", "night_outage", "wants_backup"]
    return steps


def start_fresh() -> None:
    st.session_state.quiz_answers = DEFAULT_ANSWERS.copy()
    st.session_state.question_index = 0
    st.session_state.committed_answers = None
    st.session_state.committed_sig = None
    st.session_state.last_decision = None
