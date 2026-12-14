"""Page 2: Country Explorer."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components.ui import inject_custom_css, require_dataset
from app.utils.data_loader import load_panel_data
from src.visualization.charts import indicator_label, plot_country_vs_global, plot_scatter_with_ols_ci


def render() -> None:
    inject_custom_css()
    st.title("Country Explorer")
    st.caption("Inspect historical energy, economic, and emissions trajectories for an individual country against global benchmarks.")

    df = load_panel_data()
    if not require_dataset(df):
        return

    countries = (
        df[["iso3", "country_name"]]
        .drop_duplicates()
        .sort_values("country_name")
        .assign(display=lambda d: d["country_name"] + " (" + d["iso3"] + ")")
    )
    options = countries["display"].tolist()
    default_idx = next((i for i, v in enumerate(options) if "(IND)" in v), 0)

    c1, c2, c3, c4 = st.columns([1.4, 1.2, 1.2, 1.2])
    with c1:
        selected_display = st.selectbox("Country", options=options, index=default_idx)
        selected_iso3 = selected_display.rsplit("(", 1)[-1].rstrip(")")
    with c2:
        year_min, year_max = int(df["year"].min()), int(df["year"].max())
        year_range = st.slider("Year Range", min_value=year_min, max_value=year_max, value=(year_min, year_max))
    with c3:
        ren_indicator = st.selectbox(
            "Renewable Indicator",
            options=["renewable_energy_pct", "renewable_electricity_pct", "fossil_fuel_pct"],
            format_func=indicator_label,
        )
    with c4:
        econ_indicator = st.selectbox(
            "Economic Indicator",
            options=["gdp_pc_const", "ln_gdp_pc_const", "gdp_growth_pct", "gross_cap_form_pct"],
            format_func=indicator_label,
        )

    sub_global = df[(df["year"] >= year_range[0]) & (df["year"] <= year_range[1])].copy()
    sub_country = sub_global[sub_global["iso3"] == selected_iso3].sort_values("year")

    if sub_country.empty:
        st.warning("No observations match the selected country and year range.")
        return

    latest = sub_country.dropna(subset=["gdp_pc_const"]).tail(1)
    latest_ren = sub_country.dropna(subset=[ren_indicator]).tail(1)
    latest_co2 = sub_country.dropna(subset=["co2_pc_tons"]).tail(1)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Economy Group", str(sub_country["economy_group"].iloc[0]))
    k2.metric(
        "Latest Renewable Share",
        f"{latest_ren[ren_indicator].iloc[0]:.1f}%" if not latest_ren.empty else "N/A",
    )
    k3.metric(
        "Latest GDP per Capita",
        f"${latest['gdp_pc_const'].iloc[0]:,.0f}" if not latest.empty else "N/A",
    )
    k4.metric(
        "Latest CO₂ per Capita",
        f"{latest_co2['co2_pc_tons'].iloc[0]:.2f} t" if not latest_co2.empty else "N/A",
    )

    left, right = st.columns(2)
    with left:
        st.plotly_chart(plot_country_vs_global(sub_global, selected_iso3, ren_indicator), width="stretch")
    with right:
        st.plotly_chart(plot_country_vs_global(sub_global, selected_iso3, econ_indicator), width="stretch")

    c_left, c_right = st.columns(2)
    with c_left:
        st.plotly_chart(
            plot_scatter_with_ols_ci(
                sub_country,
                x_col=ren_indicator,
                y_col=econ_indicator,
                color_col=None,
                title=f"{selected_iso3}: {indicator_label(econ_indicator)} vs {indicator_label(ren_indicator)}",
            ),
            width="stretch",
        )
    with c_right:
        st.plotly_chart(
            plot_scatter_with_ols_ci(
                sub_country,
                x_col=ren_indicator,
                y_col="co2_pc_tons",
                color_col=None,
                title=f"{selected_iso3}: CO₂ Emissions vs {indicator_label(ren_indicator)}",
            ),
            width="stretch",
        )

    st.subheader("Multi-Country Comparison")
    compare_choices = st.multiselect(
        "Compare additional countries",
        options=options,
        default=[v for v in options if any(code in v for code in ("(IND)", "(DEU)", "(USA)", "(CHN)"))][:4],
    )
    if compare_choices:
        iso_list = [v.rsplit("(", 1)[-1].rstrip(")") for v in compare_choices]
        comp_df = sub_global[sub_global["iso3"].isin(iso_list)].dropna(subset=[ren_indicator])
        if not comp_df.empty:
            fig = px.line(
                comp_df,
                x="year",
                y=ren_indicator,
                color="country_name",
                markers=True,
                title=f"Cross-Country Comparison — {indicator_label(ren_indicator)}",
                labels={ren_indicator: indicator_label(ren_indicator), "year": "Year"},
            )
            st.plotly_chart(fig, width="stretch")


render()
