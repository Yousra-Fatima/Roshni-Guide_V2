"""Wizard question rendering and draft-vs-applied controls."""
from __future__ import annotations

from typing import Any

import streamlit as st

from technical.quiz_inputs import QUESTION_META


def render_question_control(question_id: str, current: dict[str, Any]) -> dict[str, Any]:
    changes: dict[str, Any] = {}
    if question_id == "ke":
        choice = st.radio(
            "Provider",
            ["Yes, K-Electric", "No, another utility"],
            index=0 if current.get("is_ke_consumer", True) else 1,
            key="q_ke",
        )
        changes["is_ke_consumer"] = choice.startswith("Yes")
    elif question_id == "category":
        opts = ["Home / Apartment", "Shop / Office (Commercial)", "Factory / Warehouse (Industrial)"]
        cur = current.get("category", opts[0])
        idx = opts.index(cur) if cur in opts else 0
        changes["category"] = st.radio("Category", opts, index=idx, key="q_cat")
    elif question_id == "language":
        opts = ["English", "Roman Urdu"]
        cur = current.get("language", opts[0])
        changes["language"] = st.radio("Language", opts, index=opts.index(cur) if cur in opts else 0, key="q_lang")
    elif question_id == "roof_suitable":
        val = st.radio(
            "Roof & permission",
            ["Yes (owned/approved & unshaded)", "No (rented, shaded, or no permission)"],
            index=0 if current.get("roof_suitable", True) else 1,
            key="q_roof",
        )
        changes["roof_suitable"] = val.startswith("Yes")
    elif question_id == "monthly_units":
        changes["monthly_units"] = st.number_input(
            "Monthly units (kWh)",
            min_value=0,
            max_value=10000,
            value=int(current.get("monthly_units") or 0),
            step=10,
            key="q_units",
        )
    elif question_id == "outage_hours":
        changes["outage_hours"] = st.slider(
            "Worst-case outage duration (hours)",
            min_value=0,
            max_value=24,
            value=int(current.get("outage_hours") or 0),
            key="q_outage",
        )
    elif question_id == "night_outage":
        changes["night_outage"] = st.checkbox(
            "Outages occur in the evening or at night",
            value=bool(current.get("night_outage", False)),
            key="q_night",
        )
    elif question_id == "wants_backup":
        changes["wants_backup"] = st.checkbox(
            "I want essential appliances to stay on during outages",
            value=bool(current.get("wants_backup", True)),
            key="q_backup",
        )
    return changes


def render_wizard_step(steps: list[str], current: dict[str, Any]) -> dict[str, Any] | None:
    idx = min(st.session_state.question_index, len(steps) - 1)
    qid = steps[idx]
    title, subtitle, num = QUESTION_META[qid]

    st.progress((idx + 1) / len(steps), text=f"Question {num} ({idx + 1} of {len(steps)})")
    st.header(title)
    st.caption(subtitle)

    changes = render_question_control(qid, current)
    merged = {**current, **changes}

    col_back, col_next = st.columns([1, 1.5])
    with col_back:
        if idx > 0 and st.button("Back", use_container_width=True):
            st.session_state.question_index = idx - 1
            st.rerun()
    with col_next:
        label = "See recommendation" if idx == len(steps) - 1 else "Continue"
        if st.button(label, type="primary", use_container_width=True):
            st.session_state.quiz_answers = merged
            st.session_state.question_index = idx + 1
            st.rerun()
    return None
