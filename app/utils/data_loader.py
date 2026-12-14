"""Cached data and model-artifact loaders for the Streamlit dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.config import DATA_PROCESSED_DIR, FINAL_PANEL_FILENAME, TABLES_DIR


@st.cache_data(show_spinner=False)
def load_panel_data() -> pd.DataFrame:
    """Load the cleaned panel dataset."""
    path = DATA_PROCESSED_DIR / FINAL_PANEL_FILENAME
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def load_table_csv(filename: str) -> pd.DataFrame:
    """Load an exported analysis table CSV if available."""
    path = TABLES_DIR / filename
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)
