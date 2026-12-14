"""Page 1: Global Overview."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components.ui import inject_custom_css, render_methodological_banner, require_dataset
from app.utils.data_loader import load_panel_data
from src.visualization.charts import PALETTE, plot_global_trends


def render() -> None:
    inject_custom_css()
    st.title("Global Overview")
    st.caption("Cross-country empirical patterns in renewable energy, economic development, and CO₂ emissions.")

    df = load_panel_data()
    if not require_dataset(df):
        return

    render_methodological_banner()

    year_min, year_max = int(df["year"].min()), int(df["year"].max())
    f1, f2 = st.columns([1.2, 1.0])
    with f1:
        yr_range = st.slider("Year Window", year_min, year_max, (year_min, year_max), key="overview_years")
    with f2:
        group_filter = st.selectbox("Economy Group", ["All", "Developed", "Developing"], key="overview_group")

    sub = df[(df["year"] >= yr_range[0]) & (df["year"] <= yr_range[1])].copy()
    if group_filter != "All":
        sub = sub[sub["economy_group"] == group_filter]
    if sub.empty:
        st.warning("No observations match the selected filters.")
        return

    latest_year = int(sub.dropna(subset=["renewable_energy_pct"])["year"].max()) if sub["renewable_energy_pct"].notna().any() else yr_range[1]
    ren_yr_max = int(sub.dropna(subset=["renewable_energy_pct"])["year"].max()) if sub["renewable_energy_pct"].notna().any() else yr_range[1]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Economies Covered", f"{sub['iso3'].nunique():,}")
    col2.metric("Year Coverage", f"{yr_range[0]}–{yr_range[1]}")
    col3.metric(
        "Avg Renewable Energy",
        f"{sub['renewable_energy_pct'].mean():.1f}%" if sub["renewable_energy_pct"].notna().any() else "N/A",
        help=f"Mean renewable energy share (% of total final energy consumption; WDI series available through {ren_yr_max}).",
    )
    col4.metric(
        "Avg GDP per Capita",
        f"${sub['gdp_pc_const'].mean():,.0f}" if sub["gdp_pc_const"].notna().any() else "N/A",
        help="Mean GDP per capita in constant 2015 US$.",
    )
    col5.metric(
        "Avg CO₂ per Capita",
        f"{sub['co2_pc_tons'].mean():.2f} t" if sub["co2_pc_tons"].notna().any() else "N/A",
        help="Mean CO₂ emissions in metric tons per capita (WDI EN.GHG.CO2.PC.CE.AR5).",
    )

    st.subheader("Global Annual Trends")
    selected_metrics = st.multiselect(
        "Indicators to display",
        options=[
            "renewable_energy_pct",
            "renewable_electricity_pct",
            "fossil_fuel_pct",
            "gdp_pc_const",
            "gdp_growth_pct",
            "co2_pc_tons",
        ],
        default=["renewable_energy_pct", "gdp_pc_const", "co2_pc_tons"],
    )
    if selected_metrics:
        st.plotly_chart(plot_global_trends(sub, selected_metrics), width="stretch")
    else:
        st.warning("Select at least one indicator to plot global trends.")

    st.subheader(f"Developed vs Developing Snapshot ({latest_year})")
    snap = sub[sub["year"] == latest_year].copy()
    if not snap.empty and "economy_group" in snap.columns:
        grp_summary = (
            snap.groupby("economy_group", as_index=False)[
                ["renewable_energy_pct", "fossil_fuel_pct", "gdp_pc_const", "co2_pc_tons"]
            ]
            .mean(numeric_only=True)
            .round(2)
        )
        c1, c2 = st.columns([1.1, 1.4])
        with c1:
            st.dataframe(grp_summary, width="stretch", hide_index=True)
        with c2:
            fig = px.box(
                snap.dropna(subset=["renewable_energy_pct"]),
                x="economy_group",
                y="renewable_energy_pct",
                color="economy_group",
                color_discrete_map=PALETTE,
                title=f"Renewable Energy Share Distribution ({latest_year})",
                labels={"renewable_energy_pct": "Renewable Energy (% of final energy)", "economy_group": "Economy Group"},
            )
            st.plotly_chart(fig, width="stretch")


render()
