"""Shared UI styling, KPI cards, and empty-state guards for the dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st


def inject_custom_css() -> None:
    """Apply clean research-grade styling without heavy visual clutter."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
        }
        div[data-testid="stMetric"] {
            background-color: rgba(21, 128, 61, 0.05);
            border: 1px solid rgba(21, 128, 61, 0.18);
            border-radius: 8px;
            padding: 0.75rem 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def require_dataset(df: pd.DataFrame) -> bool:
    """Display an actionable error state if the processed dataset is missing or empty."""
    if df.empty:
        st.error(
            "Processed panel dataset not found or empty. "
            "Run `python run_pipeline.py` to fetch and clean World Bank data."
        )
        return False
    return True


def render_methodological_banner() -> None:
    """Display consistent reminder distinguishing statistical association from causation."""
    st.info(
        "**Methodological Note:** Observational OLS and panel regressions measure conditional "
        "statistical associations across countries and years; they do not independently prove causality.",
        icon="ℹ️",
    )
