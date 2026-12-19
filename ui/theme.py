"""Clean responsive styling and footer for Karachi Roshni Guide."""
from __future__ import annotations

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        .block-container { max-width: 820px; padding-top: 1.4rem; padding-bottom: 3rem; }
        .roshni-footer {
            border-top: 1px solid rgba(20, 125, 120, 0.2);
            margin-top: 2rem;
            padding-top: 0.9rem;
            font-size: 0.82rem;
            color: #566b6a;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    st.markdown(
        '<div class="roshni-footer"><strong>Reminder:</strong> Educational prototype only. '
        "Verify tariffs, roof conditions, and written quotes before investing.</div>",
        unsafe_allow_html=True,
    )
