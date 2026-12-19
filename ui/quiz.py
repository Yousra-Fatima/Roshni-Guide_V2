"""Wizard question rendering matching Roshni-Guide-main look and feel."""
from __future__ import annotations

from typing import Any

import streamlit as st

from commercial.bill_model import estimate_monthly_bill_pkr, fixed_charge_per_kw
from commercial.financial_analysis import TARIFF_PATH, load_json
from technical.load_calculations import DIRECT_USE_PROFILES
from technical.appliance_advice import (
    backup_options,
    build_critical_appliances,
    default_backup_ids,
    default_quantity,
    savings_options,
)
from technical.load_calculations import aggregate_critical_load
from technical.quiz_inputs import (
    OPTIONAL_QUESTIONS,
    REQUIRED_CHOICE_QUESTIONS,
    SANCTIONED_LOAD_CHOICES,
    UNKNOWN_SANCTIONED_LOAD_KW,
    SHOP_TARIFF_CHOICES,
    FACTORY_TARIFF_CHOICES,
    SKIP_VALUES,
    UNIT_RANGES,
    clean_optional,
    end_edit,
    visible_questions,
)
from technical.solar_assessment import roof_capacity_limit_kw
from ui.i18n import LANGUAGES, appliance_label, profile_label, question_text, t

SECONDS_PER_QUESTION = 6
CATEGORY_OPTIONS = ["Home / Apartment", "Shop / Office (Commercial)", "Factory / Warehouse (Industrial)"]
CATEGORY_KEYS = {
    "Home / Apartment": "cat_home",
    "Shop / Office (Commercial)": "cat_shop",
    "Factory / Warehouse (Industrial)": "cat_factory",
}


@st.cache_data(show_spinner=False)
def _tariff_cfg() -> dict[str, Any]:
    return load_json(TARIFF_PATH)


def render_brand_header(tag: str = "KARACHI · K-ELECTRIC", language: str = "English") -> None:
    st.markdown(
        f"""
        <div class="brand-row">
          <div class="brand-mark">☀️</div>
          <div>
            <div class="brand-name">Karachi Roshni Guide</div>
            <div class="brand-subtitle">{t("brand_subtitle", language)}</div>
          </div>
          <div class="brand-spacer"></div>
          <div class="brand-tag">{tag}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_progress(index: int, total: int, language: str = "English") -> None:
    pct = int(((index + 1) / max(1, total)) * 100)
    remaining = max(0, total - index)
    minutes = max(1, round(remaining * SECONDS_PER_QUESTION / 60))
    st.markdown(
        f"""
        <div class="progress-meta">
          <span>{t("step_of", language, i=index + 1, n=total)}</span>
          <span>{pct}% · {t("min_left", language, m=minutes)}</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width:{pct}%;"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _muted(text: str) -> None:
    st.markdown(f'<div class="roshni-muted">{text}</div>', unsafe_allow_html=True)


def _start_value(value: Any) -> int | None:
    try:
        return int(value) if value not in (None, "") and float(value) > 0 else None
    except (TypeError, ValueError):
        return None


def _set_language() -> None:
    """Apply the language choice immediately so the next screen is already translated."""
    st.session_state.quiz_answers["language"] = st.session_state.q_lang


def render_question_control(question_id: str, current: dict[str, Any], language: str = "English") -> dict[str, Any]:
    changes: dict[str, Any] = {}
    if question_id == "language":
        cur = current.get("language", LANGUAGES[0])
        changes["language"] = st.radio(
            t("lbl_language", language),
            list(LANGUAGES),
            index=LANGUAGES.index(cur) if cur in LANGUAGES else 0,
            key="q_lang",
            on_change=_set_language,
        )
    elif question_id == "ke":
        changes["is_ke_consumer"] = st.radio(
            t("lbl_provider", language),
            [True, False],
            index=0 if current.get("is_ke_consumer", True) else 1,
            format_func=lambda v: t("ke_yes" if v else "ke_no", language),
            key="q_ke",
        )
    elif question_id == "category":
        cur = current.get("category", CATEGORY_OPTIONS[0])
        changes["category"] = st.radio(
            t("lbl_category", language),
            CATEGORY_OPTIONS,
            index=CATEGORY_OPTIONS.index(cur) if cur in CATEGORY_OPTIONS else 0,
            format_func=lambda v: t(CATEGORY_KEYS[v], language),
            key="q_cat",
        )
    elif question_id == "roof_suitable":
        changes["roof_suitable"] = st.radio(
            t("lbl_roof", language),
            [True, False],
            index=0 if current.get("roof_suitable", True) else 1,
            format_func=lambda v: t("roof_yes" if v else "roof_no", language),
            key="q_roof",
        )
    elif question_id == "monthly_units":
        slot = st.container()  # the field is drawn here, above the "I do not know" checkbox
        unsure = st.checkbox(
            t("units_unsure", language),
            value=bool(current.get("units_range")),
            key="q_units_unsure",
        )
        with slot:
            if unsure:
                keys = list(UNIT_RANGES)
                saved = current.get("units_range")
                choice = st.radio(
                    t("lbl_units_range", language),
                    keys,
                    index=keys.index(saved) if saved in keys else None,
                    format_func=lambda k: t(f"range_{k}", language),
                    key="q_units_range",
                )
                changes["units_range"] = choice
                changes["monthly_units"] = UNIT_RANGES[choice] if choice else None
                if choice:
                    _muted(t("fb_units_range", language, u=UNIT_RANGES[choice]))
            else:
                val = st.number_input(
                    t("lbl_units", language),
                    min_value=0,
                    # Homes stay under 10,000 units; factories can use far more.
                    max_value=10000 if current.get("category", "Home / Apartment") == "Home / Apartment" else 10_000_000,
                    value=None if current.get("units_range") else _start_value(current.get("monthly_units")),
                    step=10,
                    placeholder=t("type_number", language),
                    key="q_units",
                )
                if val:
                    st.markdown(
                        f'<div class="range-value">{val:,} <span>{t("per_month_units", language)}</span></div>',
                        unsafe_allow_html=True,
                    )
                    _muted(t("fb_units_day", language, d=f"{val / 30:.1f}"))
                    bill = None if current.get("category", "Home / Apartment") != "Home / Apartment" else estimate_monthly_bill_pkr(
                        val,
                        _tariff_cfg(),
                        current.get("category", "Home / Apartment"),
                        protected=bool(current.get("protected_rolling_history")),
                        sanctioned_load_kw=current.get("sanctioned_load_kw"),
                    )
                    if bill is not None:
                        _muted(t("fb_rough_bill", language, b=f"{bill:,.0f}"))
                changes["units_range"] = None
                changes["monthly_units"] = val
        cat_now = current.get("category", "Home / Apartment")
        if cat_now in ("Home / Apartment", "Shop / Office (Commercial)"):
            # Prepaid meters: no quarterly adjustment (S.R.O. 2356(I)/2026).
            changes["prepaid_meter"] = st.checkbox(
                t("lbl_prepaid", language),
                value=bool(current.get("prepaid_meter", False)),
                key="q_prepaid",
            )
        else:
            changes["prepaid_meter"] = False
        if cat_now == "Factory / Warehouse (Industrial)":
            # Incremental consumption package (S.R.O. 2100(I)/2026): optional, from the bill.
            inc = st.number_input(
                t("lbl_incremental", language),
                min_value=0,
                max_value=10_000_000,
                value=_start_value(current.get("incremental_units")),
                step=10,
                placeholder=t("lbl_incremental_ph", language),
                key="q_incremental",
            )
            changes["incremental_units"] = inc or 0
        else:
            changes["incremental_units"] = 0  # the package is for industrial consumers only
    elif question_id == "outage_hours":
        val = st.slider(
            t("lbl_outage", language),
            min_value=0,
            max_value=24,
            value=int(current.get("outage_hours") or 0),
            key="q_outage",
        )
        st.markdown(
            f'<div class="range-value">{val} <span>{t("per_day_hours", language)}</span></div>',
            unsafe_allow_html=True,
        )
        if val > 0:
            _muted(t("fb_outage", language, p=round(val / 24 * 100)))
        changes["outage_hours"] = val
    elif question_id == "sanctioned_load_kw" and current.get("category", "Home / Apartment") != "Home / Apartment":
        # Shops and factories: the load must be typed from the bill. No guess, no default.
        saved_b = current.get("sanctioned_load_kw")
        changes["sanctioned_load_kw"] = st.number_input(
            t("lbl_load_biz", language),
            min_value=0.5,
            max_value=100000.0,
            value=float(saved_b) if saved_b not in (None, "") and not current.get("load_unknown") else None,
            step=0.5,
            placeholder=t("type_number", language),
            key="q_load_biz",
        )
        changes["load_unknown"] = False
    elif question_id == "sanctioned_load_kw":
        # Homes: no pre-selected answer. "I don't know" uses 2 kW.
        # Choices follow the SRO limits: 1 kW lifeline cap and the 5 kW step.
        is_home = True
        saved = current.get("sanctioned_load_kw")
        if current.get("load_unknown"):
            preset = "unknown"
        elif saved in (None, ""):
            preset = None
        elif float(saved) in SANCTIONED_LOAD_CHOICES:
            preset = float(saved)
        else:
            preset = "other"

        def _load_label(v: float | str) -> str:
            if v == "unknown":
                return t("load_unknown", language)  # homes only: 2 kW is used
            if v == "other":
                return t("load_other", language)
            if v == 1.0 and is_home:
                return t("load_1", language)
            return t("load_n", language, k=f"{v:g}")

        choice = st.radio(
            t("lbl_load", language),
            SANCTIONED_LOAD_CHOICES,
            index=None if preset is None else SANCTIONED_LOAD_CHOICES.index(preset),
            format_func=_load_label,
            key="q_load",
        )
        load: float | None
        if choice is None:
            load = None
        elif choice == "other":
            load = st.number_input(
                t("lbl_load_other", language),
                min_value=0.5,
                max_value=100000.0,
                value=float(saved) if saved and float(saved) > 5 else 6.0,
                step=0.5,
                key="q_load_other",
            )
        elif choice == "unknown":
            load = UNKNOWN_SANCTIONED_LOAD_KW
        else:
            load = float(choice)
        changes["sanctioned_load_kw"] = None if load is None else float(load)
        changes["load_unknown"] = choice == "unknown"
        # Instant feedback for homes: the fixed charge at this load.
        units_now = current.get("monthly_units")
        if load and units_now and is_home:
            rate = fixed_charge_per_kw(
                float(units_now),
                _tariff_cfg(),
                protected=bool(current.get("protected_rolling_history")),
                sanctioned_load_kw=load,
            )
            if rate:
                _muted(t("fb_fixed", language, f=f"{rate * load:,.0f}", r=f"{rate:,.0f}"))
    elif question_id == "business_tariff":
        # Shops and factories pick the tariff printed on their bill (NEPRA Annex-C).
        options = (
            SHOP_TARIFF_CHOICES
            if current.get("category") == "Shop / Office (Commercial)"
            else FACTORY_TARIFF_CHOICES
        )
        saved_t = current.get("business_tariff")
        changes["business_tariff"] = st.radio(
            t("lbl_tariff", language),
            options,
            index=options.index(saved_t) if saved_t in options else None,
            format_func=lambda x: t(f"tf_{x}", language),
            key="q_tariff",
        )
    elif question_id == "has_tou_meter":
        # Decides flat rate vs Annex-C peak/off-peak rates. Nothing pre-selected.
        saved_m = current.get("has_tou_meter")
        changes["has_tou_meter"] = st.radio(
            t("lbl_tou", language),
            [True, False],
            index=None if saved_m is None else (0 if saved_m else 1),
            format_func=lambda v: t("tou_yes" if v else "tou_no", language),
            key="q_tou",
        )
    elif question_id == "tou_units":
        # Exact peak and off-peak units from the bill. Their total replaces monthly units.
        c1, c2 = st.columns(2)
        with c1:
            peak = st.number_input(
                t("lbl_peak_units", language), min_value=0, max_value=10_000_000,
                value=_start_value(current.get("peak_units")), step=10,
                placeholder=t("type_number", language), key="q_peak_units",
            )
        with c2:
            off = st.number_input(
                t("lbl_off_peak_units", language), min_value=0, max_value=10_000_000,
                value=_start_value(current.get("off_peak_units")), step=10,
                placeholder=t("type_number", language), key="q_off_peak_units",
            )
        changes["peak_units"], changes["off_peak_units"] = peak, off
        if peak is not None and off is not None and peak + off > 0:
            changes["monthly_units"] = peak + off
            changes["units_range"] = None
            _muted(t("fb_tou_total", language, u=f"{peak + off:,}"))
    elif question_id == "protected_history":
        # Protected rule: 200 units or less in each of the last 6 months.
        changes["protected_rolling_history"] = st.checkbox(
            t("lbl_protected", language),
            value=bool(current.get("protected_rolling_history", False)),
            key="q_protected",
        )
    elif question_id == "night_outage":
        changes["night_outage"] = st.checkbox(
            t("lbl_night", language),
            value=bool(current.get("night_outage", False)),
            key="q_night",
        )
    elif question_id == "wants_backup":
        changes["wants_backup"] = st.checkbox(
            t("lbl_backup", language),
            value=bool(current.get("wants_backup", True)),
            key="q_backup",
        )
    elif question_id == "backup_appliances":
        saved = current.get("backup_appliances")
        saved = default_backup_ids() if saved is None else saved
        chosen = [
            aid
            for aid in backup_options()
            if st.checkbox(
                appliance_label(aid, default_quantity(aid), language),
                value=aid in saved,
                key=f"q_bk_{aid}",
            )
        ]
        if chosen:
            kw, _, _ = aggregate_critical_load(build_critical_appliances(chosen))
            _muted(t("fb_backup", language, kw=f"{kw:.2f}"))
        changes["backup_appliances"] = chosen
    elif question_id == "main_appliances":
        saved = current.get("main_appliances") or []
        changes["main_appliances"] = [
            aid
            for aid in savings_options()
            if st.checkbox(
                appliance_label(aid, 1, language),
                value=aid in saved,
                key=f"q_main_{aid}",
            )
        ]
    elif question_id == "load_profile":
        opts = list(DIRECT_USE_PROFILES)
        cur = current.get("load_profile", "Mixed daytime and evening use")
        changes["load_profile"] = st.radio(
            t("lbl_profile", language),
            opts,
            index=opts.index(cur) if cur in opts else 1,
            format_func=lambda v: profile_label(v, language),
            key="q_profile",
        )
    elif question_id == "roof_area_m2":
        val = st.number_input(
            t("lbl_roof_area", language),
            min_value=0,
            max_value=5000,
            value=_start_value(current.get("roof_area_m2")),
            step=5,
            placeholder=t("type_number", language),
            key="q_roof_area",
        )
        if val:
            st.markdown(
                f'<div class="range-value">{val:,} <span>{t("sq_m", language)}</span></div>',
                unsafe_allow_html=True,
            )
            limit = roof_capacity_limit_kw(float(val), float(current.get("usable_roof_percent", 80.0)))
            if limit:
                _muted(t("fb_roof", language, kw=f"{limit:.1f}"))
        changes["roof_area_m2"] = val
    elif question_id == "actual_monthly_bill_pkr":
        val = st.number_input(
            t("lbl_bill", language),
            min_value=0,
            max_value=1_000_000,
            value=_start_value(current.get("actual_monthly_bill_pkr")),
            step=500,
            placeholder=t("type_number", language),
            key="q_actual_bill",
        )
        if val:
            st.markdown(
                f'<div class="range-value">{val:,} <span>{t("pkr", language)}</span></div>',
                unsafe_allow_html=True,
            )
        changes["actual_monthly_bill_pkr"] = val
    return changes


def _advance(merged: dict[str, Any], previous: dict[str, Any], idx: int) -> None:
    """Save answers and move on. In edit mode, return straight to the results."""
    st.session_state.quiz_answers = merged
    if st.session_state.get("edit_mode", False):
        end_edit()
        # Back to results unless the edit added a question the user has not seen yet.
        same_category = merged.get("category") == previous.get("category")
        if same_category and set(visible_questions(merged)) <= set(visible_questions(previous)):
            st.session_state.question_index = len(visible_questions(merged))
        else:
            # The set of questions changed (new category, tariff or meter answer),
            # so walk through the new ones normally.
            st.session_state.question_index = idx + 1
    else:
        st.session_state.question_index = idx + 1
    st.rerun()


def render_wizard_step(steps: list[str], current: dict[str, Any]) -> dict[str, Any] | None:
    language = current.get("language", "English")
    idx = min(st.session_state.question_index, len(steps) - 1)
    qid = steps[idx]
    title, subtitle = question_text(qid, language)
    optional = qid in OPTIONAL_QUESTIONS
    editing = bool(st.session_state.get("edit_mode", False))

    render_brand_header(language=language)
    render_progress(idx, len(steps), language)

    label = f"{t('question', language)} {idx + 1:02d}"  # numbered by position so branching leaves no gaps
    if optional:
        label += f" · {t('optional', language)}"
    st.markdown(
        f"""
        <div class="question-panel">
          <div class="question-number">{label}</div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="answer-panel">', unsafe_allow_html=True)
    changes = render_question_control(qid, current, language)
    st.markdown("</div>", unsafe_allow_html=True)

    help_key = {"monthly_units": "help_units", "actual_monthly_bill_pkr": "help_bill"}.get(qid)
    if help_key:
        with st.expander(t("help_title", language)):
            st.write(t(help_key, language))

    merged = clean_optional({**current, **changes})
    blocked = qid == "monthly_units" and not (merged.get("monthly_units") or 0) > 0
    # Choice questions with nothing pre-selected: Continue stays off until one is picked.
    choice_missing = qid in REQUIRED_CHOICE_QUESTIONS and merged.get(qid) in (None, "")
    if qid == "tou_units":
        p_, o_ = merged.get("peak_units"), merged.get("off_peak_units")
        if p_ is None or o_ is None or p_ + o_ <= 0:
            choice_missing = True
            _muted(t("tou_needed", language))
    elif choice_missing:
        typed = qid == "sanctioned_load_kw" and merged.get("category", "Home / Apartment") != "Home / Apartment"
        _muted(t("load_needed" if typed else "choose_one", language))
    if blocked:
        _muted(t("units_range_needed" if merged.get("units_range") is not None or st.session_state.get("q_units_unsure") else "units_needed", language))

    show_back = idx > 0 or editing
    weights = ([1] if show_back else []) + ([1] if optional else []) + [1.5]
    st.markdown('<div class="wizard-controls">', unsafe_allow_html=True)
    cols = st.columns(weights)
    slot = 0
    if show_back:
        with cols[slot]:
            if st.button(t("cancel" if editing else "back", language), use_container_width=True, key="btn_back"):
                if editing:
                    end_edit()
                    st.session_state.question_index = len(steps)
                else:
                    st.session_state.question_index = idx - 1
                st.rerun()
        slot += 1
    if optional:
        with cols[slot]:
            if st.button(t("skip", language), use_container_width=True, key="btn_skip"):
                _advance({**current, qid: SKIP_VALUES[qid]}, current, idx)
        slot += 1
    with cols[slot]:
        if editing:
            go_label = t("update_reco", language)
        elif idx == len(steps) - 1:
            go_label = t("see_reco", language)
        else:
            go_label = t("continue", language)
        if st.button(go_label, type="primary", use_container_width=True, disabled=blocked or choice_missing, key="btn_next"):
            _advance(merged, current, idx)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        f'<div class="privacy-note">{t("privacy_note", language)}</div>',
        unsafe_allow_html=True,
    )
    return None
