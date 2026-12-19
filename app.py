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
from commercial.adjustments import applied_adjustments
from ui.i18n import t
from ui.quiz import render_wizard_step
from ui.results import render_results
from ui.theme import apply_theme, render_footer

def adjustment_note(decision, cfg: dict, language: str) -> str:
    """Say exactly which fuel and quarterly adjustments the PKR figures include."""
    adj = cfg.get("adjustments") or {}
    group = "business" if decision.modelled_bill_pkr else decision.tariff_table
    fca, qtr = applied_adjustments(cfg, group, prepaid=bool(answers().get("prepaid_meter")))
    if fca is None and qtr is None:
        return t("note_adj_out", language)
    if fca is not None and qtr == 0.0:
        # Lifeline or prepaid: exempt from the quarterly adjustment (S.R.O. 2356).
        return t("note_adj_fca_only", language, f=f"{fca:.2f}", fm=adj.get("fca_month") or "-")
    if fca is not None and qtr is not None:
        return t("note_adj_in", language, f=f"{fca:.2f}", fm=adj.get("fca_month") or "-",
                 q=f"{qtr:.4g}", qp=adj.get("quarterly_period") or "-")
    has_fca = fca is not None
    return t(
        "note_adj_partial", language,
        which=t("adj_fca" if has_fca else "adj_qtr", language),
        v=f"{(fca if has_fca else qtr):.2f}",
        when=(adj.get("fca_month") if has_fca else adj.get("quarterly_period")) or "-",
        missing=t("adj_qtr" if has_fca else "adj_fca", language),
    )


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
            # Daily use comes from the user's own units, not an outside source.
            needs_source=False,
        ),
        format_metric_badge(t("m_pv", language), decision.indicative_pv_kw, "kW", source_date=price_date),
    ]
    if decision.modelled_bill_pkr:
        # Shops and factories: show the Annex-C bill estimate as its own figure.
        badges.insert(
            0,
            format_metric_badge(t("m_bill", language), round(decision.modelled_bill_pkr, -2), "PKR",
                                source_date=tariff_cfg.get("as_of_date")),
        )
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
    elif decision.modelled_bill_pkr and decision.tariff_table:
        data_notes.append(t("note_business_source", language, code=decision.tariff_table))
    elif decision.tariff_table:
        # Real NEPRA rates were used for a PKR figure: say which table and source.
        table = t(f"table_{decision.tariff_table}", language)
        data_notes.append(t("note_tariff_source", language, table=table))
    if decision.fixed_charge_pkr_per_kw and decision.sanctioned_load_kw:
        # Fixed charge = rate for the user's slab x their sanctioned load answer.
        # Say it out loud, because a wrong load answer changes the bill estimate.
        r, kw = decision.fixed_charge_pkr_per_kw, decision.sanctioned_load_kw
        data_notes.append(
            t("note_fixed", language, total=f"{r * kw:,.0f}", r=f"{r:,.0f}", kw=f"{kw:g}")
        )
    if decision.tariff_table or decision.modelled_bill_pkr:
        data_notes.append(adjustment_note(decision, tariff_cfg, language))
        if (
            float(current.get("incremental_units") or 0) > 0
            and decision.modelled_bill_pkr
            and current.get("category") == "Factory / Warehouse (Industrial)"
        ):
            data_notes.append(t("note_icp_adj", language))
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
