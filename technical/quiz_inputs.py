"""Quiz state, answer contracts, and draft-vs-applied staleness helpers."""
from __future__ import annotations

import hashlib
import json
from typing import Any

import streamlit as st

from commercial.business_bill import TOU_OPTIONAL, tariff_is_tou, valid_tariffs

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
    "sanctioned_load_kw": None,   # no pre-selected answer; the user must choose
    "load_unknown": False,        # True when the user picked "I don't know" (2 kW is used)
    "business_tariff": None,      # shops: "A2_small"/"A2_large"; factories: "B-1".."B-5"
    "prepaid_meter": False,       # homes and shops: no quarterly adjustment on prepaid
    "incremental_units": 0,       # factories: units billed under the incremental package
    "has_tou_meter": None,        # True/False; asked when the tariff can be flat or peak/off-peak
    "peak_units": None,           # from a ToU bill
    "off_peak_units": None,       # from a ToU bill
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

# Sanctioned load choices (kW) offered in the quiz. They follow the limits in
# NEPRA S.R.O. 279(I)/2026 Annex-C: lifeline needs 1 kW or less (single phase),
# and 5 kW is where commercial and B-1 industrial tariffs change. "other" lets
# the user type any value (homes and businesses can have larger loads).
SANCTIONED_LOAD_CHOICES: tuple[float | str, ...] = (1.0, 2.0, 3.0, 4.0, 5.0, "other", "unknown")
UNKNOWN_SANCTIONED_LOAD_KW = 2.0  # used when the user picks "I don't know"
# Shops and factories pick their tariff category as printed on the bill.
SHOP_TARIFF_CHOICES: tuple[str, ...] = ("A2_small", "A2_large")
FACTORY_TARIFF_CHOICES: tuple[str, ...] = ("B-1", "B-2", "B-3", "B-4", "B-5")
# Questions with no pre-selected answer: Continue stays off until one is picked.
REQUIRED_CHOICE_QUESTIONS: frozenset[str] = frozenset({"sanctioned_load_kw", "business_tariff", "has_tou_meter"})
from commercial.bill_model import HOME_TOU_MIN_LOAD_KW  # noqa: E402  (one shared value)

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
    "protected_history": ("Were all of your last 6 monthly bills 200 units or less?", "K-Electric gives cheaper 'protected' rates to homes that stay at 200 units or less for 6 months in a row. Not sure? Your bill shows the units for past months. Only tick Yes if every one of the last 6 is 200 or less, because a wrong Yes makes the estimate much lower than your real bill.", "05"),
    "sanctioned_load_kw": ("What is your sanctioned load?", "Printed on your K-Electric bill as 'Sanctioned Load' (kW). It sets your monthly fixed charge, and 1 kW or less can get lifeline rates. If you are not sure, choose 'I don't know'.", "05"),
    "business_tariff": ("Which tariff category is on your bill?", "Look for 'Tariff' on your K-Electric bill, for example A-2 or B-2. It decides which rates apply.", "06"),
    "has_tou_meter": ("Does your bill show peak and off-peak units separately?", "This means you have a ToU (time of use) meter. Peak hours are about 6 pm to 10:30 pm and cost more per unit.", "07"),
    "tou_units": ("How many peak and off-peak units are on your latest bill?", "Copy both numbers from your bill. We use them instead of guessing when you use power.", "08"),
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
    category = current_answers.get("category")
    if category in ("Shop / Office (Commercial)", "Factory / Warehouse (Industrial)"):
        # Shops and factories: bill check from NEPRA Annex-C, peak hours and rough solar.
        steps += ["monthly_units", "sanctioned_load_kw", "business_tariff"]
        tariff = current_answers.get("business_tariff")
        if tariff not in valid_tariffs(category):
            tariff = None  # a tariff from the other category is not an answer
        if tariff in TOU_OPTIONAL:          # A-2 5 kW+ and B-1 can be flat or ToU
            steps.append("has_tou_meter")
        if tariff_is_tou(tariff, current_answers.get("has_tou_meter")):
            steps.append("tou_units")
        steps.append("roof_suitable")
        if current_answers.get("roof_suitable", True):
            steps.append("roof_area_m2")
        steps.append("actual_monthly_bill_pkr")
        return steps
    if category == "Home / Apartment":
        steps += ["roof_suitable", "monthly_units"]
        # Only ask about the protected rule when this month could qualify (200 units or less).
        units = current_answers.get("monthly_units")
        if units not in (None, "", 0) and float(units) <= 200:
            steps.append("protected_history")
        steps.append("sanctioned_load_kw")
        load = current_answers.get("sanctioned_load_kw")
        if load not in (None, "") and float(load) >= HOME_TOU_MIN_LOAD_KW:
            steps.append("has_tou_meter")
            if current_answers.get("has_tou_meter"):
                steps.append("tou_units")
        steps += ["outage_hours", "night_outage", "wants_backup"]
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
