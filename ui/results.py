"""Results rendering matching Roshni-Guide-main look and feel."""
from __future__ import annotations

import html
import os
from typing import Any
from urllib.parse import quote

import streamlit as st

from commercial.badges import MetricBadge
from technical.decision_rules import MISSING_LABELS, DecisionOutput
from technical.quiz_inputs import begin_edit
from ui.i18n import (
    appliance_name,
    appliance_tip,
    confidence_label,
    format_answer,
    is_ur,
    missing_name,
    pathway_label,
    question_text,
    t,
    tm,
)
from ui.quiz import render_brand_header


def _badge_text(b: MetricBadge, language: str) -> str:
    kind = t(f"kind_{b.kind}", language)
    value = f"{b.value_text} {b.unit}".strip()
    return f"{b.label}: {value} [{kind}]"


def _tip_stats(tip: Any, language: str) -> str:
    return t("tip_stats", language, u=tip.typical_units, s=tip.saving_units)


def _savings_total(decision: DecisionOutput, language: str) -> str:
    if decision.saving_pkr:
        return t("save_total_pkr", language, s=decision.saving_units_total, p=f"{decision.saving_pkr:,.0f}")
    return t("save_total", language, s=decision.saving_units_total)


def build_export_text(
    decision: DecisionOutput,
    badges: list[MetricBadge],
    ai_summary: str | None = None,
    language: str = "English",
) -> str:
    lines = [
        t("ex_title", language),
        f"{t('ex_pathway', language)}: {pathway_label(decision.pathway, language)}",
        f"{t('ex_headline', language)}: {tm(decision.headline, language)}",
        f"{t('ex_confidence', language)}: {confidence_label(decision.confidence, language)}",
        "",
        t("ex_do_now", language),
    ]
    lines.extend(f"- {tm(item, language)}" for item in decision.do_now)
    if decision.appliance_tips:
        lines.extend(["", t("k_save", language)])
        for tip in decision.appliance_tips:
            lines.append(
                f"- {appliance_name(tip.appliance_id, language)}: {appliance_tip(tip.appliance_id, language)} "
                f"({_tip_stats(tip, language)})"
            )
        lines.append(f"- {_savings_total(decision, language)}")
    lines.extend(["", t("ex_verify", language)])
    lines.extend(f"- {tm(item, language)}" for item in decision.verify_next)
    if badges:
        lines.append(f"- {t('ex_tracked', language)}")
        lines.extend(
            f"  * {b.inline_text() if not is_ur(language) else _badge_text(b, language)}" for b in badges
        )
    lines.extend(["", t("ex_safety", language)])
    lines.extend(f"- {tm(w, language)}" for w in decision.warnings)
    lines.append(f"- {t('ex_disclaimer', language)}")
    if ai_summary:
        lines.extend(["", t("ex_recap", language), ai_summary.strip()])
    return "\n".join(lines)


def build_share_text(
    decision: DecisionOutput,
    badges: list[MetricBadge],
    language: str = "English",
    app_url: str = "",
) -> str:
    """Short, non personal summary for sharing. Contains no bill or usage numbers."""
    lines = [
        t("share_title", language),
        f"{pathway_label(decision.pathway, language)}",
        tm(decision.headline, language),
    ]
    for b in badges:
        # Keep the short share private: no usage or bill figures.
        if b.kind != "missing_input" and b.label not in (t("m_daily", language), t("m_bill", language)):
            lines.append(f"{b.label}: {b.value_text} {b.unit}".strip())
    lines.append(f"{t('share_foot', language)} {app_url}" if app_url else t("share_foot_nolink", language))
    return "\n".join(lines)


# WhatsApp links break when they get too long (some phones and browsers cut
# URLs at about 2,000 to 4,000 characters). We keep the *encoded* link under
# this limit so the button always opens WhatsApp with the message filled in.
WHATSAPP_MAX_URL = 3500
WHATSAPP_BASE = "https://wa.me/?text="


def whatsapp_url(text: str) -> str:
    """Turn plain text into a wa.me link. WhatsApp then lets the user pick a chat."""
    return WHATSAPP_BASE + quote(text)


def fit_for_whatsapp(text: str, trimmed_note: str, max_url: int = WHATSAPP_MAX_URL) -> str:
    """Shorten text line by line until its wa.me link fits under max_url.

    Whole lines are dropped from the end (never cut mid-word), then a note is
    added telling the reader to download the .txt file for the full version.
    Short text is returned unchanged.
    """
    if len(whatsapp_url(text)) <= max_url:
        return text
    lines = text.splitlines()
    while lines:
        candidate = "\n".join(lines + ["", trimmed_note])
        if len(whatsapp_url(candidate)) <= max_url:
            return candidate
        lines.pop()
    return trimmed_note


def build_full_share_text(
    decision: DecisionOutput,
    badges: list[MetricBadge],
    language: str = "English",
    app_url: str = "",
    ai_summary: str = "",
) -> str:
    """Full report for WhatsApp: the same content as the downloaded .txt plan,
    plus the app link at the end, shortened if needed so the link still works.

    Note: unlike build_share_text, this DOES include bill and usage numbers,
    so the UI shows a privacy warning before the user shares it.
    """
    report = build_export_text(decision, badges, ai_summary=ai_summary, language=language)
    footer = f"{t('share_foot', language)} {app_url}" if app_url else t("share_foot_nolink", language)
    # Reserve room for the footer first so the app link is never trimmed away.
    body = fit_for_whatsapp(
        report,
        t("share_trimmed", language),
        max_url=WHATSAPP_MAX_URL - len(quote("\n\n" + footer)),
    )
    return f"{body}\n\n{footer}"


def _setting(name: str, default: str = "") -> str:
    """Environment first, then Streamlit secrets. Never raises when no secrets file exists."""
    value = os.getenv(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def generate_optional_summary(decision: DecisionOutput, language: str) -> str:
    api_key = _setting("OPENAI_API_KEY")
    if not api_key:
        if is_ur(language):
            return f"{tm(decision.headline, language)}. Pehle efficiency aur site checks mukammal karein."
        return f"{decision.headline}. Complete efficiency and site verification before buying."
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=_setting("OPENAI_BASE_URL", "https://api.openai.com/v1"))
        resp = client.chat.completions.create(
            model=_setting("AI_MODEL", "gpt-4o-mini"),
            temperature=0.3,
            messages=[
                {"role": "system", "content": f"Summarize this deterministic pathway in {language}. Do not change numbers."},
                {"role": "user", "content": f"Pathway: {decision.pathway}; Headline: {decision.headline}"},
            ],
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        return f"{tm(decision.headline, language)}. (Offline fallback used.)"


def _items_html(items: list[str], language: str) -> str:
    return "".join(f"<li>{html.escape(tm(item, language))}</li>" for item in items)


def _list_card(kicker: str, items: list[str], language: str) -> None:
    if not items:
        return
    st.markdown(f'<div class="result-kicker">{kicker}</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="roshni-card summary-card"><ul>{_items_html(items, language)}</ul></div>',
        unsafe_allow_html=True,
    )


def _savings_card(decision: DecisionOutput, language: str) -> None:
    if not decision.appliance_tips:
        return
    st.markdown(f'<div class="result-kicker">{t("k_save", language)}</div>', unsafe_allow_html=True)
    items = "".join(
        f"<li><strong>{html.escape(appliance_name(tip.appliance_id, language))}</strong>: "
        f"{html.escape(appliance_tip(tip.appliance_id, language))}<br>"
        f'<span class="roshni-muted">{html.escape(_tip_stats(tip, language))}</span></li>'
        for tip in decision.appliance_tips
    )
    st.markdown(
        f'<div class="roshni-card summary-card"><ul>{items}</ul>'
        f'<div class="roshni-muted"><strong>{html.escape(_savings_total(decision, language))}</strong></div></div>',
        unsafe_allow_html=True,
    )


def _cached_summary(decision: DecisionOutput, language: str) -> str:
    """Call the optional AI recap once per result, not on every Streamlit rerun."""
    key = ("recap", decision.pathway, decision.headline, language)
    cache = st.session_state.setdefault("recap_cache", {})
    if key not in cache:
        cache[key] = generate_optional_summary(decision, language)
    return cache[key]


def _render_edit_panel(steps: list[str], answers_state: dict[str, Any], language: str) -> None:
    with st.expander(t("edit_answers", language)):
        for qid in steps:
            title, _ = question_text(qid, language)
            text_col, btn_col = st.columns([3, 1])
            with text_col:
                st.markdown(
                    f"**{title}**  \n{_answer_text(qid, answers_state, language)}"
                )
            with btn_col:
                if st.button(t("edit", language), key=f"edit_{qid}", use_container_width=True):
                    begin_edit(qid, steps)
                    st.rerun()


def _answer_text(qid: str, answers_state: dict[str, Any], language: str) -> str:
    """Answer shown in 'Edit my answers'."""
    if qid == "tou_units":
        return t(
            "tou_answer", language,
            p=f"{int(answers_state.get('peak_units') or 0):,}",
            o=f"{int(answers_state.get('off_peak_units') or 0):,}",
        )
    return format_answer(
        qid, answers_state.get(_state_key(qid)), language, units_range=answers_state.get("units_range")
    )


def _state_key(qid: str) -> str:
    return {"ke": "is_ke_consumer", "protected_history": "protected_rolling_history"}.get(qid, qid)


def render_results(
    decision: DecisionOutput,
    badges: list[MetricBadge],
    *,
    is_stale_draft: bool = False,
    language: str = "English",
    on_restart: Any = None,
    data_notes: list[str] | None = None,
    steps: list[str] | None = None,
    answers_state: dict[str, Any] | None = None,
) -> None:
    render_brand_header(t("result_tag", language), language)

    if is_stale_draft:
        st.warning(t("stale", language))

    st.markdown(
        f"""
        <div class="roshni-card result-card">
          <div class="roshni-badge">{html.escape(pathway_label(decision.pathway, language).upper())} · {html.escape(confidence_label(decision.confidence, language).upper())}</div>
          <h2>{html.escape(tm(decision.headline, language))}</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Two metrics per row keeps long values such as cost ranges readable on a phone.
    for start in range(0, len(badges), 2):
        row = badges[start : start + 2]
        cols = st.columns(2)
        for col, b in zip(cols, row):
            with col:
                st.metric(b.label, f"{b.value_text} {b.unit}".strip())
                st.caption(t(f"kind_{b.kind}", language) + (f" · {b.source_date}" if b.source_date else ""))

    for note in data_notes or []:
        st.caption(note)

    _savings_card(decision, language)
    _list_card(t("k_do_now", language), decision.do_now, language)

    st.markdown(f'<div class="result-kicker">{t("k_why", language)}</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="roshni-card summary-card"><ul>{_items_html(decision.why_this_path, language)}</ul></div>',
        unsafe_allow_html=True,
    )
    _list_card(t("k_change", language), decision.counterfactuals, language)
    _list_card(t("k_verify", language), decision.verify_next, language)

    check_items = list(decision.warnings)
    if decision.missing_inputs:
        names = ", ".join(
            missing_name(MISSING_LABELS.get(m, m), language) for m in decision.missing_inputs
        )
        check_items.append(t("missing_prefix", language, names=names))
    if check_items:
        # Open by default when confidence is low, so important caveats are never hidden.
        with st.expander(
            t("double_check", language, n=len(check_items)),
            expanded=decision.confidence.startswith("Low"),
        ):
            st.markdown(
                f'<div class="roshni-card summary-card"><ul>{_items_html(check_items, language)}</ul></div>',
                unsafe_allow_html=True,
            )

    summary = _cached_summary(decision, language)
    with st.expander(t("recap", language)):
        st.write(summary)

    if steps and answers_state:
        _render_edit_panel(steps, answers_state, language)

    export_text = build_export_text(decision, badges, ai_summary=summary, language=language)
    # --- WhatsApp share -------------------------------------------------
    # APP_URL comes from an environment variable or Streamlit secrets (see
    # README). If it is empty the message still works, just without a link.
    app_url = _setting("APP_URL")
    share_options = [t("share_short", language), t("share_full", language)]
    share_choice = st.radio(
        t("share_choice", language),
        share_options,
        horizontal=True,
        key="share_choice",
    )
    if share_choice == share_options[1]:
        # Full report: same as the .txt download, so warn about private numbers.
        st.caption(t("share_full_warn", language))
        share_text = build_full_share_text(decision, badges, language, app_url, ai_summary=summary)
    else:
        # Short summary: recommendation, panel size and cost range only.
        share_text = build_share_text(decision, badges, language, app_url)
    st.markdown('<div class="bottom-actions">', unsafe_allow_html=True)
    st.link_button(t("whatsapp", language), whatsapp_url(share_text), use_container_width=True)
    st.download_button(
        t("download", language),
        data=export_text,
        file_name="roshni_action_plan.txt",
        mime="text/plain",
        use_container_width=True,
    )
    if callable(on_restart) and st.button(t("start_fresh", language), use_container_width=True):
        on_restart()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
