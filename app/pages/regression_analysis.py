"""Page 5: Econometric Analysis (Predefined Research Models & Dynamic Builder)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from app.components.ui import inject_custom_css, render_methodological_banner, require_dataset
from app.utils.data_loader import load_panel_data, load_table_csv
from src.analysis.interpretation import interpret_coefficient_row
from src.analysis.regression import (
    PREDEFINED_MODELS,
    fit_ols_specification,
    fit_panel_fixed_effects,
)
from src.visualization.charts import indicator_label, plot_residuals_vs_fitted

CANDIDATE_DEPENDENTS = [
    "ln_gdp_pc_const",
    "gdp_pc_const",
    "gdp_growth_pct",
    "ln_co2_pc_tons",
    "co2_pc_tons",
]

CANDIDATE_INDEPENDENTS = [
    "renewable_energy_pct",
    "lag1_renewable_energy_pct",
    "renewable_electricity_pct",
    "fossil_fuel_pct",
    "ln_gdp_pc_const",
    "gdp_pc_const",
    "energy_use_pc_kgoe",
    "ln_energy_use_pc_kgoe",
    "gross_cap_form_pct",
    "industry_gdp_pct",
    "trade_openness_pct",
    "fdi_gdp_pct",
    "inflation_pct",
    "urban_pop_pct",
]

# Prevent regressing a variable on its own direct mathematical transformation
EXCLUDED_COUNTERPARTS: dict[str, set[str]] = {
    "ln_gdp_pc_const": {"ln_gdp_pc_const", "gdp_pc_const"},
    "gdp_pc_const": {"ln_gdp_pc_const", "gdp_pc_const"},
    "ln_co2_pc_tons": {"ln_co2_pc_tons", "co2_pc_tons"},
    "co2_pc_tons": {"ln_co2_pc_tons", "co2_pc_tons"},
    "ln_energy_use_pc_kgoe": {"ln_energy_use_pc_kgoe", "energy_use_pc_kgoe"},
    "energy_use_pc_kgoe": {"ln_energy_use_pc_kgoe", "energy_use_pc_kgoe"},
}


def _render_model_details(out, key_prefix: str) -> None:
    """Display metrics, coefficients, VIF, diagnostics, and residual plot for a model."""
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Observations (N)", f"{out.n_obs:,}")
    m2.metric("Countries", f"{out.n_entities:,}")
    m3.metric("R²", f"{out.r_squared:.4f}")
    if out.r_squared_within is not None:
        m4.metric("Within R²", f"{out.r_squared_within:.4f}")
    else:
        m4.metric("Adjusted R²", f"{out.adj_r_squared:.4f}")

    st.markdown(f"**Formula:** `{out.formula}` | **Estimator:** `{out.estimator}`")
    st.dataframe(out.coefficients.round(5), width="stretch", hide_index=True)

    is_log_y = out.dependent.startswith("ln_")
    if "renewable_energy_pct" in set(out.coefficients["variable"]):
        r_row = out.coefficients[out.coefficients["variable"] == "renewable_energy_pct"].iloc[0]
        st.caption(
            interpret_coefficient_row(
                dependent=out.dependent,
                variable="renewable_energy_pct",
                coef=float(r_row["coef"]),
                std_err=float(r_row["std_err"]),
                p_value=float(r_row["p_value"]),
                is_log_y=is_log_y,
            )
        )

    if out.diagnostics is not None:
        d_left, d_right = st.columns([1.0, 1.4])
        with d_left:
            st.markdown("**Variance Inflation Factors (VIF)**")
            st.dataframe(out.diagnostics.vif, width="stretch", hide_index=True)
        with d_right:
            st.markdown("**Residual Diagnostics**")
            st.plotly_chart(
                plot_residuals_vs_fitted(
                    out.fitted_values,
                    out.residuals,
                    title=f"{out.title} — Residuals vs Fitted",
                ),
                width="stretch",
                key=f"{key_prefix}_resid_plot",
            )

        st.markdown("**Assumption & Specification Tests**")
        st.dataframe(
            out.diagnostics.tests[["test", "statistic", "p_value", "interpretation", "corrective_action"]],
            width="stretch",
            hide_index=True,
        )

        if not out.diagnostics.influential_points.empty:
            with st.expander("Top Influential Country-Year Observations (Cook's Distance)"):
                st.caption(f"Threshold 4/n = {out.diagnostics.cooks_threshold:.4f}; {out.diagnostics.n_influential} observations exceed threshold.")
                st.dataframe(out.diagnostics.influential_points.round(5), width="stretch", hide_index=True)


def render() -> None:
    inject_custom_css()
    st.title("Econometric Analysis")
    st.caption("Inspect predefined academic models (Models A–E) or test custom exploratory OLS/panel specifications.")

    df = load_panel_data()
    if not require_dataset(df):
        return

    render_methodological_banner()

    tab_predefined, tab_robust, tab_custom = st.tabs(
        [
            "Predefined Research Models (A–E)",
            "Robustness & Sensitivity Checks",
            "Exploratory Regression Builder",
        ]
    )

    with tab_predefined:
        comp_df = load_table_csv("model_comparison.csv")
        if not comp_df.empty:
            st.subheader("Cross-Specification Model Comparison")
            st.dataframe(comp_df, width="stretch", hide_index=True)

        spec_map = {m.title: m for m in PREDEFINED_MODELS}
        selected_title = st.selectbox("Select Predefined Research Model", list(spec_map.keys()))
        spec = spec_map[selected_title]
        st.write(spec.description)

        try:
            if spec.estimator == "OLS_HC3":
                out = fit_ols_specification(
                    df,
                    model_id=spec.model_id,
                    title=spec.title,
                    dependent=spec.dependent,
                    independents=spec.independents,
                    cov_type="HC3",
                )
            else:
                out = fit_panel_fixed_effects(
                    df,
                    model_id=spec.model_id,
                    title=spec.title,
                    dependent=spec.dependent,
                    independents=spec.independents,
                    entity_effects=True,
                    time_effects=True,
                    cluster_entity=True,
                )
            _render_model_details(out, key_prefix=spec.model_id)
        except Exception as exc:
            st.error(f"Could not estimate {spec.title}: {exc}")

    with tab_robust:
        st.subheader("Econometric Robustness & Sensitivity Checks")
        st.write(
            "Evaluates stability across energy-mix collinearity (`fossil_fuel_pct`), "
            "traditional biomass vs modern renewable electricity (`renewable_electricity_pct`), "
            "1-year lagged renewables, log energy intensity, extreme-outlier exclusion, and country coverage thresholds."
        )
        rob_df = load_table_csv("robustness_checks.csv")
        if not rob_df.empty:
            st.dataframe(rob_df, width="stretch", hide_index=True)
        else:
            st.info("Run `python run_pipeline.py --skip-fetch` to generate `robustness_checks.csv`.")

    with tab_custom:
        st.warning(
            "**Exploratory Sandbox:** Models built here are user-configured sensitivity checks "
            "and are distinct from the study's predefined research specifications (Models A–E)."
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            dep_var = st.selectbox(
                "Dependent Variable",
                [c for c in CANDIDATE_DEPENDENTS if c in df.columns],
                format_func=indicator_label,
            )
        with c2:
            reg_type = st.selectbox(
                "Specification",
                [
                    "Pooled OLS (HC3 Robust SE)",
                    "Pooled OLS (Classical SE)",
                    "Country Fixed Effects (Clustered SE)",
                    "Two-Way Fixed Effects: Country + Year (Clustered SE)",
                ],
            )
        with c3:
            group_choice = st.selectbox("Country Group", ["All", "Developed", "Developing"], key="dyn_group")

        excluded = EXCLUDED_COUNTERPARTS.get(dep_var, {dep_var})
        avail_indep = [c for c in CANDIDATE_INDEPENDENTS if c in df.columns and c not in excluded]
        default_indep = [c for c in ("renewable_energy_pct", "fossil_fuel_pct", "gross_cap_form_pct") if c in avail_indep]
        indep_vars = st.multiselect(
            "Independent Variables",
            options=avail_indep,
            default=default_indep,
            format_func=indicator_label,
        )

        year_min, year_max = int(df["year"].min()), int(df["year"].max())
        yr_range = st.slider("Estimation Year Range", year_min, year_max, (year_min, year_max), key="dyn_years")

        if not indep_vars:
            st.info("Select at least one independent variable to run the exploratory regression.")
            return

        sub = df[(df["year"] >= yr_range[0]) & (df["year"] <= yr_range[1])].copy()
        if group_choice != "All":
            sub = sub[sub["economy_group"] == group_choice]

        try:
            if reg_type == "Pooled OLS (HC3 Robust SE)":
                custom_out = fit_ols_specification(
                    sub, "custom", "Exploratory OLS (HC3)", dep_var, indep_vars, cov_type="HC3"
                )
            elif reg_type == "Pooled OLS (Classical SE)":
                custom_out = fit_ols_specification(
                    sub, "custom", "Exploratory OLS (Classical)", dep_var, indep_vars, cov_type="nonrobust"
                )
            elif reg_type == "Country Fixed Effects (Clustered SE)":
                custom_out = fit_panel_fixed_effects(
                    sub, "custom", "Exploratory Country FE", dep_var, indep_vars, entity_effects=True, time_effects=False
                )
            else:
                custom_out = fit_panel_fixed_effects(
                    sub, "custom", "Exploratory Two-Way FE", dep_var, indep_vars, entity_effects=True, time_effects=True
                )
            _render_model_details(custom_out, key_prefix="custom_exploratory")
        except Exception as exc:
            st.error(f"Estimation failed for the selected configuration: {exc}")


render()
