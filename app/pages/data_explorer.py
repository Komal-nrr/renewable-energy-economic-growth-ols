"""Page 6: Data Explorer & CSV Export."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from app.components.ui import inject_custom_css, require_dataset
from app.utils.data_loader import load_panel_data, load_table_csv


def render() -> None:
    inject_custom_css()
    st.title("Data Explorer")
    st.caption("Filter, inspect, and export the cleaned panel dataset and regression outputs.")

    df = load_panel_data()
    if not require_dataset(df):
        return

    c1, c2, c3 = st.columns([1.4, 1.0, 1.2])
    with c1:
        search_q = st.text_input("Search Country (name or ISO3)", value="")
    with c2:
        group_filter = st.selectbox("Economy Group", ["All", "Developed", "Developing"], key="data_group")
    with c3:
        year_min, year_max = int(df["year"].min()), int(df["year"].max())
        yr_range = st.slider("Year Range", year_min, year_max, (year_min, year_max), key="data_years")

    default_cols = [
        c
        for c in (
            "iso3",
            "country_name",
            "region",
            "economy_group",
            "year",
            "renewable_energy_pct",
            "fossil_fuel_pct",
            "gdp_pc_const",
            "gdp_growth_pct",
            "co2_pc_tons",
            "energy_use_pc_kgoe",
        )
        if c in df.columns
    ]
    selected_cols = st.multiselect("Columns to Display", options=list(df.columns), default=default_cols)

    filtered = df[(df["year"] >= yr_range[0]) & (df["year"] <= yr_range[1])].copy()
    if group_filter != "All":
        filtered = filtered[filtered["economy_group"] == group_filter]
    if search_q.strip():
        q = search_q.strip().lower()
        filtered = filtered[
            filtered["country_name"].astype(str).str.lower().str.contains(q, na=False)
            | filtered["iso3"].astype(str).str.lower().str.contains(q, na=False)
        ]

    if not selected_cols:
        st.warning("Select at least one column to view the dataset.")
        return

    st.write(f"Showing **{len(filtered):,}** rows across **{filtered['iso3'].nunique()}** economies.")
    st.dataframe(filtered[selected_cols], width="stretch", hide_index=True)

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            label="Download Filtered Dataset (CSV)",
            data=filtered[selected_cols].to_csv(index=False).encode("utf-8"),
            file_name="filtered_renewable_energy_panel.csv",
            mime="text/csv",
        )

    comp_df = load_table_csv("model_comparison.csv")
    with d2:
        if not comp_df.empty:
            st.download_button(
                label="Download Regression Comparison Table (CSV)",
                data=comp_df.to_csv(index=False).encode("utf-8"),
                file_name="model_comparison.csv",
                mime="text/csv",
            )


render()
