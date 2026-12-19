"""Karachi Roshni Guide: modular Streamlit entrypoint."""
from __future__ import annotations

import streamlit as st

from commercial.badges import format_metric_badge, format_range_badge
from commercial.financial_analysis import PRICES_PATH, TARIFF_PATH, estimate_capex_range_pkr, load_json
from technical.decision_rules import evaluate_household_pathway
from technical.quiz_inputs import (
    answers,
    clean_optional,
    commit_answers,
    initialize_quiz,
    is_result_stale,
    start_fresh,
    visible_questions,
)
from ui.i18n import t
from ui.quiz import render_wizard_step
from ui.results import render_results
from ui.theme import apply_theme, render_footer

st.set_page_config(page_title="Karachi Roshni Guide", page_icon="☀️", layout="centered")
apply_theme()
initialize_quiz()

tariff_cfg = load_json(TARIFF_PATH)
price_cfg = load_json(PRICES_PATH)

current = answers()
language = current.get("language", "English")
steps = visible_questions(current)

if st.session_state.question_index >= len(steps):
    if st.session_state.last_decision is None or st.session_state.committed_sig is None:
        decision = evaluate_household_pathway(clean_optional(current))
        st.session_state.last_decision = decision
        commit_answers(current)
    else:
        decision = st.session_state.last_decision

    stale = is_result_stale(current)
    price_date = price_cfg.get("as_of_date")
    badges = [
        format_metric_badge(
            t("m_daily", language),
            decision.daily_kwh,
            t("u_units_day", language),
            is_missing="monthly_units" in decision.missing_inputs,
            source_date=tariff_cfg.get("as_of_date"),
        ),
        format_metric_badge(t("m_pv", language), decision.indicative_pv_kw, "kW", source_date=price_date),
    ]
    if decision.indicative_pv_kw > 0 or decision.indicative_battery_kwh > 0:
        capex = estimate_capex_range_pkr(decision.indicative_pv_kw, decision.indicative_battery_kwh, price_cfg)
        badges.append(
            format_range_badge(
                t("m_cost", language),
                capex["low"],
                capex["high"],
                "PKR",
                joiner=t("to", language),
                is_quote=bool(price_cfg.get("is_verified_quote")),
                source_date=price_date,
            )
        )
    data_notes: list[str] = []
    if tariff_cfg.get("is_sample_assumption"):
        data_notes.append(t("note_tariff", language))
    if not price_cfg.get("is_verified_quote"):
        data_notes.append(t("note_prices", language))
    if decision.appliance_tips:
        data_notes.append(t("note_appliances", language))
    render_results(
        decision,
        badges,
        is_stale_draft=stale,
        language=language,
        on_restart=start_fresh,
        data_notes=data_notes,
        steps=steps,
        answers_state=current,
    )
else:
    render_wizard_step(steps, current)

render_footer(language)
