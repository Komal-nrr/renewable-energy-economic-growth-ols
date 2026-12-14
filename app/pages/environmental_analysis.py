"""Page 4: Environmental Analysis."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import plotly.express as px
import streamlit as st

from app.components.ui import inject_custom_css, render_methodological_banner, require_dataset
from app.utils.data_loader import load_panel_data
from src.visualization.charts import PALETTE, indicator_label, plot_scatter_with_ols_ci


def render() -> None:
    inject_custom_css()
    st.title("Environmental Analysis")
    st.caption("Examine CO₂ emissions per capita, fossil fuel dependence, and energy intensity across economies.")

    df = load_panel_data()
    if not require_dataset(df):
        return

    render_methodological_banner()

    f1, f2, f3 = st.columns([1.2, 1.0, 1.0])
    with f1:
        year_min, year_max = int(df["year"].min()), int(df["year"].max())
        yr_range = st.slider("Year Range", year_min, year_max, (year_min, year_max))
    with f2:
        group_filter = st.selectbox("Economy Group", ["All", "Developed", "Developing"])
    with f3:
        exclude_outliers = st.checkbox("Exclude 3×IQR CO₂ outliers", value=False, key="env_outliers")

    sub = df[(df["year"] >= yr_range[0]) & (df["year"] <= yr_range[1])].copy()
    if group_filter != "All":
        sub = sub[sub["economy_group"] == group_filter]
    if exclude_outliers and "is_outlier_co2_pc_tons" in sub.columns:
        sub = sub[~sub["is_outlier_co2_pc_tons"]]

    if sub.empty:
        st.warning("No observations match the selected filters.")
        return

    c1, c2 = st.columns(2)
    with c1:
        co2_trend = sub.groupby(["year", "economy_group"], as_index=False)["co2_pc_tons"].mean(numeric_only=True)
        fig1 = px.line(
            co2_trend,
            x="year",
            y="co2_pc_tons",
            color="economy_group",
            color_discrete_map=PALETTE,
            markers=True,
            title="Mean CO₂ Emissions per Capita Trends (metric tons)",
        )
        st.plotly_chart(fig1, width="stretch")
    with c2:
        mix_trend = sub.groupby("year", as_index=False)[["renewable_energy_pct", "fossil_fuel_pct"]].mean(numeric_only=True)
        fig2 = px.line(
            mix_trend.melt(id_vars="year", var_name="source", value_name="share_pct"),
            x="year",
            y="share_pct",
            color="source",
            markers=True,
            title="Global Mean Renewable vs Fossil Energy Share (%)",
        )
        st.plotly_chart(fig2, width="stretch")

    st.subheader("Renewable Energy vs Log CO₂ Emissions per Capita")
    st.plotly_chart(
        plot_scatter_with_ols_ci(
            sub,
            x_col="renewable_energy_pct",
            y_col="ln_co2_pc_tons",
            color_col="economy_group" if group_filter == "All" else None,
        ),
        width="stretch",
    )

    st.subheader("Energy Use per Capita vs CO₂ Emissions per Capita")
    st.plotly_chart(
        plot_scatter_with_ols_ci(
            sub,
            x_col="ln_energy_use_pc_kgoe",
            y_col="ln_co2_pc_tons",
            color_col="economy_group" if group_filter == "All" else None,
            title=f"{indicator_label('ln_co2_pc_tons')} vs {indicator_label('ln_energy_use_pc_kgoe')}",
        ),
        width="stretch",
    )

    latest_yr = int(sub.dropna(subset=["co2_pc_tons"])["year"].max()) if sub["co2_pc_tons"].notna().any() else yr_range[1]
    snap = sub[sub["year"] == latest_yr].dropna(subset=["co2_pc_tons", "renewable_energy_pct"])
    if not snap.empty:
        st.subheader(f"Environmental Performance Leaders & High-Intensity Emitters ({latest_yr})")
        l_col, r_col = st.columns(2)
        with l_col:
            low_emit = snap.nsmallest(10, "co2_pc_tons")[["country_name", "economy_group", "co2_pc_tons", "renewable_energy_pct"]]
            st.markdown("**Lowest CO₂ per Capita**")
            st.dataframe(low_emit.round(2), width="stretch", hide_index=True)
        with r_col:
            high_emit = snap.nlargest(10, "co2_pc_tons")[["country_name", "economy_group", "co2_pc_tons", "renewable_energy_pct"]]
            st.markdown("**Highest CO₂ per Capita**")
            st.dataframe(high_emit.round(2), width="stretch", hide_index=True)


render()
