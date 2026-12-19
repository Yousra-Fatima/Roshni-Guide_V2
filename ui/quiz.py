"""Wizard question rendering matching Roshni-Guide-main look and feel."""
from __future__ import annotations

from typing import Any

import streamlit as st

from technical.quiz_inputs import QUESTION_META


def render_brand_header(tag: str = "KARACHI · K-ELECTRIC") -> None:
    st.markdown(
        f"""
        <div class="brand-row">
          <div class="brand-mark">☀️</div>
          <div>
            <div class="brand-name">Karachi Roshni Guide</div>
            <div class="brand-subtitle">Household solar &amp; backup decision support</div>
          </div>
          <div class="brand-spacer"></div>
          <div class="brand-tag">{tag}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_progress(index: int, total: int) -> None:
    pct = int(((index + 1) / max(1, total)) * 100)
    st.markdown(
        f"""
        <div class="progress-meta">
          <span>STEP {index + 1} OF {total}</span>
          <span>{pct}%</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width:{pct}%;"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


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
        val = st.number_input(
            "Monthly units (kWh)",
            min_value=0,
            max_value=10000,
            value=int(current.get("monthly_units") or 0),
            step=10,
            key="q_units",
        )
        st.markdown(f'<div class="range-value">{val} <span>kWh / month</span></div>', unsafe_allow_html=True)
        changes["monthly_units"] = val
    elif question_id == "outage_hours":
        val = st.slider(
            "Worst-case outage duration (hours)",
            min_value=0,
            max_value=24,
            value=int(current.get("outage_hours") or 0),
            key="q_outage",
        )
        st.markdown(f'<div class="range-value">{val} <span>hours / day</span></div>', unsafe_allow_html=True)
        changes["outage_hours"] = val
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

    render_brand_header()
    render_progress(idx, len(steps))

    st.markdown(
        f"""
        <div class="question-panel">
          <div class="question-number">QUESTION {num}</div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="answer-panel">', unsafe_allow_html=True)
    changes = render_question_control(qid, current)
    st.markdown("</div>", unsafe_allow_html=True)

    merged = {**current, **changes}

    st.markdown('<div class="wizard-controls">', unsafe_allow_html=True)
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
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        '<div class="privacy-note">A few quick questions · You can go back and change any answer</div>',
        unsafe_allow_html=True,
    )
    return None
