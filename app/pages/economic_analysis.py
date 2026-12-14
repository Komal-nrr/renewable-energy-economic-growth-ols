"""Page 3: Economic Analysis."""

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
from src.visualization.charts import PALETTE, indicator_label, plot_scatter_with_ols_ci


def render() -> None:
    inject_custom_css()
    st.title("Economic Analysis")
    st.caption("Explore economic growth, GDP per capita trajectories, and associations with renewable energy adoption.")

    df = load_panel_data()
    if not require_dataset(df):
        return

    render_methodological_banner()

    f1, f2, f3, f4 = st.columns([1.2, 1.0, 1.2, 1.0])
    with f1:
        year_min, year_max = int(df["year"].min()), int(df["year"].max())
        yr_range = st.slider("Year Window", year_min, year_max, (year_min, year_max))
    with f2:
        group_filter = st.selectbox("Economy Group", ["All", "Developed", "Developing"])
    with f3:
        y_metric = st.selectbox(
            "Economic Outcome",
            ["ln_gdp_pc_const", "gdp_pc_const", "gdp_growth_pct"],
            format_func=indicator_label,
        )
    with f4:
        exclude_outliers = st.checkbox("Exclude 3×IQR outliers", value=False, key="econ_outliers")

    sub = df[(df["year"] >= yr_range[0]) & (df["year"] <= yr_range[1])].copy()
    if group_filter != "All":
        sub = sub[sub["economy_group"] == group_filter]
    if exclude_outliers:
        out_col = "is_outlier_gdp_growth_pct" if y_metric == "gdp_growth_pct" else "is_outlier_gdp_pc_const"
        if out_col in sub.columns:
            sub = sub[~sub[out_col]]

    if sub.empty:
        st.warning("No observations match the selected filters.")
        return

    c1, c2 = st.columns(2)
    with c1:
        gdp_trend = sub.groupby(["year", "economy_group"], as_index=False)["gdp_pc_const"].mean(numeric_only=True)
        fig1 = px.line(
            gdp_trend,
            x="year",
            y="gdp_pc_const",
            color="economy_group",
            color_discrete_map=PALETTE,
            markers=True,
            title="Mean GDP per Capita Trends (Constant 2015 US$)",
        )
        st.plotly_chart(fig1, width="stretch")
    with c2:
        growth_trend = sub.groupby(["year", "economy_group"], as_index=False)["gdp_growth_pct"].mean(numeric_only=True)
        fig2 = px.line(
            growth_trend,
            x="year",
            y="gdp_growth_pct",
            color="economy_group",
            color_discrete_map=PALETTE,
            markers=True,
            title="Mean Annual GDP Growth Trends (%)",
        )
        st.plotly_chart(fig2, width="stretch")

    st.subheader("Renewable Energy vs Economic Outcome (OLS Fit & 95% CI)")
    st.plotly_chart(
        plot_scatter_with_ols_ci(
            sub,
            x_col="renewable_energy_pct",
            y_col=y_metric,
            color_col="economy_group" if group_filter == "All" else None,
        ),
        width="stretch",
    )

    st.subheader("Top & Bottom Economies by Renewable Energy Share (Latest Available Year)")
    latest_yr = int(sub.dropna(subset=["renewable_energy_pct"])["year"].max()) if sub["renewable_energy_pct"].notna().any() else yr_range[1]
    snap = sub[sub["year"] == latest_yr].dropna(subset=["renewable_energy_pct", "gdp_pc_const"])
    if not snap.empty:
        top10 = snap.nlargest(10, "renewable_energy_pct")[["country_name", "economy_group", "renewable_energy_pct", "gdp_pc_const", "gdp_growth_pct"]]
        bot10 = snap.nsmallest(10, "renewable_energy_pct")[["country_name", "economy_group", "renewable_energy_pct", "gdp_pc_const", "gdp_growth_pct"]]
        l_col, r_col = st.columns(2)
        with l_col:
            st.markdown(f"**Highest Renewable Share ({latest_yr})**")
            st.dataframe(top10.round(2), width="stretch", hide_index=True)
        with r_col:
            st.markdown(f"**Lowest Renewable Share ({latest_yr})**")
            st.dataframe(bot10.round(2), width="stretch", hide_index=True)


render()
