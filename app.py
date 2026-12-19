"""Karachi Roshni Guide — modular Streamlit entrypoint."""
from __future__ import annotations

import streamlit as st

from commercial.badges import format_metric_badge
from commercial.financial_analysis import PRICES_PATH, TARIFF_PATH, estimate_capex_pkr, load_json
from technical.decision_rules import evaluate_household_pathway
from technical.quiz_inputs import (
    answers,
    commit_answers,
    initialize_quiz,
    is_result_stale,
    start_fresh,
    visible_questions,
)
from ui.quiz import render_wizard_step
from ui.results import render_results
from ui.theme import apply_theme, render_footer

st.set_page_config(page_title="Karachi Roshni Guide", page_icon="☀️", layout="centered")
apply_theme()
initialize_quiz()

tariff_cfg = load_json(TARIFF_PATH)
price_cfg = load_json(PRICES_PATH)

current = answers()
steps = visible_questions(current)

if st.session_state.question_index >= len(steps):
    if st.session_state.last_decision is None or st.session_state.committed_sig is None:
        decision = evaluate_household_pathway(current)
        st.session_state.last_decision = decision
        commit_answers(current)
    else:
        decision = st.session_state.last_decision

    stale = is_result_stale(current)
    capex = estimate_capex_pkr(decision.indicative_pv_kw, decision.indicative_battery_kwh, price_cfg)
    badges = [
        format_metric_badge(
            "Daily usage",
            decision.daily_kwh,
            "kWh/day",
            is_missing="monthly_units" in decision.missing_inputs,
            source_date=tariff_cfg.get("as_of_date"),
        ),
        format_metric_badge("Indicative PV", decision.indicative_pv_kw, "kW", source_date=price_cfg.get("as_of_date")),
        format_metric_badge(
            "Indicative CAPEX",
            capex,
            "PKR",
            is_quote=bool(price_cfg.get("is_verified_quote")),
            source_date=price_cfg.get("as_of_date"),
        ),
    ]
    render_results(
        decision,
        badges,
        is_stale_draft=stale,
        language=current.get("language", "English"),
        on_restart=start_fresh,
    )
else:
    render_wizard_step(steps, current)

render_footer()
