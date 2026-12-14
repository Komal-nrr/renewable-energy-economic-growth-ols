"""Main Streamlit application entrypoint for Renewable Energy & Sustainability Analytics."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

st.set_page_config(
    page_title="Renewable Energy & Economic Development",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

pages = [
    st.Page("pages/overview.py", title="Global Overview", icon="🌍", default=True),
    st.Page("pages/country_analysis.py", title="Country Explorer", icon="🏳️"),
    st.Page("pages/economic_analysis.py", title="Economic Analysis", icon="📈"),
    st.Page("pages/environmental_analysis.py", title="Environmental Analysis", icon="🌿"),
    st.Page("pages/regression_analysis.py", title="Econometric Analysis", icon="📊"),
    st.Page("pages/data_explorer.py", title="Data Explorer", icon="🗂️"),
]

with st.sidebar:
    st.markdown("### Renewable Energy & Growth")
    st.caption("Empirical OLS & Panel Econometrics Platform (World Bank WDI)")

pg = st.navigation(pages)
pg.run()
