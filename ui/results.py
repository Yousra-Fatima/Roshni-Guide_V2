"""Results rendering matching Roshni-Guide-main look and feel."""
from __future__ import annotations

import os
from typing import Any

import streamlit as st

from commercial.badges import MetricBadge
from technical.decision_rules import DecisionOutput
from ui.quiz import render_brand_header


def build_export_text(
    decision: DecisionOutput,
    badges: list[MetricBadge],
    ai_summary: str | None = None,
) -> str:
    lines = [
        "KARACHI ROSHNI GUIDE — ACTION SUMMARY (ESTIMATE ONLY)",
        f"Pathway: {decision.pathway}",
        f"Headline: {decision.headline}",
        f"Confidence: {decision.confidence}",
        "",
        "1. DO NOW (EFFICIENCY & QUICK WINS)",
    ]
    lines.extend(f"- {item}" for item in decision.do_now)
    lines.extend(["", "2. VERIFY NEXT (SITE, TARIFF & QUOTES)"])
    lines.extend(f"- {item}" for item in decision.verify_next)
    if badges:
        lines.append("- Tracked figures:")
        lines.extend(f"  * {b.inline_text()}" for b in badges)
    lines.extend(["", "3. SAFETY & DISCLAIMERS"])
    lines.extend(f"- {w}" for w in decision.warnings)
    lines.append("- Educational prototype only; not an official bill or certified design.")
    if ai_summary:
        lines.extend(["", "OPTIONAL PLAIN-LANGUAGE RECAP (NON-AUTHORITATIVE)", ai_summary.strip()])
    return "\n".join(lines)


def generate_optional_summary(decision: DecisionOutput, language: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        if language == "Roman Urdu":
            return f"{decision.headline}. Pehle efficiency aur site checks mukammal karein."
        return f"{decision.headline}. Complete efficiency and site verification before buying."
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=api_key,
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip(),
        )
        resp = client.chat.completions.create(
            model=os.getenv("AI_MODEL", "gpt-4o-mini").strip(),
            temperature=0.3,
            messages=[
                {
                    "role": "system",
                    "content": f"Summarize this deterministic pathway in {language}. Do not change numbers.",
                },
                {"role": "user", "content": f"Pathway: {decision.pathway}; Headline: {decision.headline}"},
            ],
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        return f"{decision.headline}. (Offline fallback used.)"


def render_results(
    decision: DecisionOutput,
    badges: list[MetricBadge],
    *,
    is_stale_draft: bool = False,
    language: str = "English",
    on_restart: Any = None,
) -> None:
    render_brand_header("DECISION SUMMARY")

    if is_stale_draft:
        st.warning("Answers changed since this result was calculated. Re-run to refresh recommendations.")

    st.markdown(
        f"""
        <div class="roshni-card result-card">
          <div class="roshni-badge">{decision.pathway.upper()} · {decision.confidence.upper()}</div>
          <h2>{decision.headline}</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if badges:
        cols = st.columns(min(len(badges), 3))
        for i, b in enumerate(badges):
            with cols[i % len(cols)]:
                st.metric(b.label, f"{b.value_text} {b.unit}".strip())
                st.caption(
                    b.kind.replace("_", " ").title() + (f" · {b.source_date}" if b.source_date else "")
                )

    st.markdown('<div class="result-kicker">WHY THIS PATH</div>', unsafe_allow_html=True)
    reasons_html = "".join(f"<li>{item}</li>" for item in decision.why_this_path)
    st.markdown(f'<div class="roshni-card summary-card"><ul>{reasons_html}</ul></div>', unsafe_allow_html=True)

    if decision.counterfactuals:
        st.markdown('<div class="result-kicker">WHAT COULD CHANGE THIS</div>', unsafe_allow_html=True)
        cf_html = "".join(f"<li>{item}</li>" for item in decision.counterfactuals)
        st.markdown(f'<div class="roshni-card summary-card"><ul>{cf_html}</ul></div>', unsafe_allow_html=True)

    summary = generate_optional_summary(decision, language)
    with st.expander("Plain-language recap (optional)"):
        st.write(summary)

    export_text = build_export_text(decision, badges, ai_summary=summary)
    st.markdown('<div class="bottom-actions">', unsafe_allow_html=True)
    st.download_button(
        "Download action plan (.txt)",
        data=export_text,
        file_name="roshni_action_plan.txt",
        mime="text/plain",
        use_container_width=True,
    )
    if callable(on_restart) and st.button("Start fresh", use_container_width=True):
        on_restart()
    st.markdown("</div>", unsafe_allow_html=True)
