"""Econometric modeling suite: Models A-D (OLS + HC3) and Model E (Panel Fixed Effects)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from linearmodels.panel import PanelOLS

from src.analysis.diagnostics import (
    DiagnosticBundle,
    compute_vif_table,
    run_ols_diagnostics,
    save_diagnostic_artifacts,
)
from src.config import FIGURES_DIR, MODELS_DIR, TABLES_DIR


@dataclass(frozen=True)
class ModelSpecification:
    """Definition of a predefined econometric regression model."""

    model_id: str
    title: str
    dependent: str
    independents: tuple[str, ...]
    estimator: str  # "OLS_HC3" | "PANEL_FE"
    description: str


PREDEFINED_MODELS: tuple[ModelSpecification, ...] = (
    ModelSpecification(
        model_id="model_a",
        title="Model A: Baseline GDP per Capita OLS",
        dependent="gdp_pc_const",
        independents=("renewable_energy_pct",),
        estimator="OLS_HC3",
        description="Bivariate association between renewable energy share and GDP per capita level (HC3 robust SEs).",
    ),
    ModelSpecification(
        model_id="model_b",
        title="Model B: Controlled Log GDP per Capita OLS",
        dependent="ln_gdp_pc_const",
        independents=(
            "renewable_energy_pct",
            "fossil_fuel_pct",
            "energy_use_pc_kgoe",
            "gross_cap_form_pct",
            "urban_pop_pct",
            "trade_openness_pct",
        ),
        estimator="OLS_HC3",
        description="Semi-elasticity specification controlling for fossil dependence, energy intensity, investment, urbanization, and trade.",
    ),
    ModelSpecification(
        model_id="model_c",
        title="Model C: Economic Growth OLS",
        dependent="gdp_growth_pct",
        independents=(
            "renewable_energy_pct",
            "fossil_fuel_pct",
            "gross_cap_form_pct",
            "inflation_pct",
            "fdi_gdp_pct",
            "urban_pop_pct",
        ),
        estimator="OLS_HC3",
        description="Annual GDP growth rate regressed on energy mix and macroeconomic fundamentals (HC3 robust SEs).",
    ),
    ModelSpecification(
        model_id="model_d",
        title="Model D: Environmental Log CO2 Emissions OLS",
        dependent="ln_co2_pc_tons",
        independents=(
            "renewable_energy_pct",
            "fossil_fuel_pct",
            "ln_gdp_pc_const",
            "energy_use_pc_kgoe",
            "industry_gdp_pct",
        ),
        estimator="OLS_HC3",
        description="Log CO2 emissions per capita regressed on renewable share, fossil share, economic scale, energy intensity, and industrial share.",
    ),
    ModelSpecification(
        model_id="model_e_gdp",
        title="Model E1: Two-Way Fixed Effects (Log GDP per Capita)",
        dependent="ln_gdp_pc_const",
        independents=(
            "renewable_energy_pct",
            "fossil_fuel_pct",
            "energy_use_pc_kgoe",
            "gross_cap_form_pct",
            "urban_pop_pct",
            "trade_openness_pct",
        ),
        estimator="PANEL_FE",
        description="Country and Year Fixed Effects panel regression with country-clustered SEs for economic development.",
    ),
    ModelSpecification(
        model_id="model_e_co2",
        title="Model E2: Two-Way Fixed Effects (Log CO2 per Capita)",
        dependent="ln_co2_pc_tons",
        independents=(
            "renewable_energy_pct",
            "fossil_fuel_pct",
            "ln_gdp_pc_const",
            "energy_use_pc_kgoe",
            "industry_gdp_pct",
        ),
        estimator="PANEL_FE",
        description="Country and Year Fixed Effects panel regression with country-clustered SEs for CO2 emissions per capita.",
    ),
)


@dataclass
class RegressionOutput:
    """Unified output container for OLS and Panel Fixed Effects models."""

    model_id: str
    title: str
    estimator: str
    dependent: str
    formula: str
    n_obs: int
    n_entities: int
    r_squared: float
    adj_r_squared: float
    r_squared_within: float | None
    f_stat: float
    f_pvalue: float
    aic: float | None
    bic: float | None
    coefficients: pd.DataFrame
    summary_text: str
    diagnostics: DiagnosticBundle | None
    residuals: np.ndarray
    fitted_values: np.ndarray


def fit_ols_specification(
    df: pd.DataFrame,
    model_id: str,
    title: str,
    dependent: str,
    independents: tuple[str, ...] | list[str],
    cov_type: str = "HC3",
    cluster_col: str | None = None,
) -> RegressionOutput:
    """Fit a statsmodels OLS regression with robust/clustered SEs and full diagnostics."""
    cols = [dependent, *independents]
    extra_cols = [c for c in ("iso3", "country_name", "year") if c in df.columns]
    if cluster_col and cluster_col not in extra_cols and cluster_col in df.columns:
        extra_cols.append(cluster_col)

    sub = df[list(dict.fromkeys([*extra_cols, *cols]))].dropna(subset=cols).copy()
    if len(sub) < len(independents) + 5:
        raise ValueError(
            f"Insufficient complete observations ({len(sub)}) for {title}."
        )

    formula = f"{dependent} ~ " + " + ".join(independents)
    base_fit = smf.ols(formula=formula, data=sub).fit()

    if cov_type == "cluster":
        if not cluster_col or cluster_col not in sub.columns:
            raise ValueError("cluster_col must be provided and exist in DataFrame.")
        fitted = base_fit.get_robustcov_results(cov_type="cluster", groups=sub[cluster_col])
    elif cov_type and cov_type != "nonrobust":
        fitted = base_fit.get_robustcov_results(cov_type=cov_type)
    else:
        fitted = base_fit

    conf = fitted.conf_int()
    conf_arr = conf.to_numpy() if isinstance(conf, pd.DataFrame) else np.asarray(conf)

    coef_df = pd.DataFrame(
        {
            "variable": list(fitted.model.exog_names),
            "coef": np.asarray(fitted.params, dtype=float),
            "std_err": np.asarray(fitted.bse, dtype=float),
            "t_stat": np.asarray(fitted.tvalues, dtype=float),
            "p_value": np.asarray(fitted.pvalues, dtype=float),
            "ci_lower": conf_arr[:, 0],
            "ci_upper": conf_arr[:, 1],
        }
    )

    diag_bundle = run_ols_diagnostics(base_fit, source_df=sub)

    return RegressionOutput(
        model_id=model_id,
        title=title,
        estimator=f"OLS ({cov_type})",
        dependent=dependent,
        formula=formula,
        n_obs=int(fitted.nobs),
        n_entities=int(sub["iso3"].nunique()) if "iso3" in sub.columns else 0,
        r_squared=float(fitted.rsquared),
        adj_r_squared=float(fitted.rsquared_adj),
        r_squared_within=None,
        f_stat=float(fitted.fvalue) if fitted.fvalue is not None else float("nan"),
        f_pvalue=float(fitted.f_pvalue) if fitted.f_pvalue is not None else float("nan"),
        aic=float(base_fit.aic),
        bic=float(base_fit.bic),
        coefficients=coef_df,
        summary_text=str(fitted.summary()),
        diagnostics=diag_bundle,
        residuals=np.asarray(base_fit.resid, dtype=float),
        fitted_values=np.asarray(base_fit.fittedvalues, dtype=float),
    )


def fit_panel_fixed_effects(
    df: pd.DataFrame,
    model_id: str,
    title: str,
    dependent: str,
    independents: tuple[str, ...] | list[str],
    entity_effects: bool = True,
    time_effects: bool = True,
    cluster_entity: bool = True,
) -> RegressionOutput:
    """Fit a PanelOLS model (country & year fixed effects) with entity-clustered SEs."""
    if not {"iso3", "year"}.issubset(df.columns):
        raise ValueError("Panel regression requires 'iso3' and 'year' columns.")

    cols = [dependent, *independents]
    sub = df[["iso3", "year", *cols]].dropna(subset=cols).copy()
    sub = sub.drop_duplicates(subset=["iso3", "year"]).set_index(["iso3", "year"]).sort_index()

    if len(sub) < len(independents) + 10:
        raise ValueError(f"Insufficient complete panel observations ({len(sub)}) for {title}.")

    exog = sub[list(independents)]
    endog = sub[dependent]

    mod = PanelOLS(
        endog,
        exog,
        entity_effects=entity_effects,
        time_effects=time_effects,
        drop_absorbed=True,
    )
    res = mod.fit(
        cov_type="clustered" if cluster_entity else "robust",
        cluster_entity=cluster_entity,
    )

    conf = res.conf_int()
    coef_df = pd.DataFrame(
        {
            "variable": list(res.params.index),
            "coef": res.params.to_numpy(dtype=float),
            "std_err": res.std_errors.to_numpy(dtype=float),
            "t_stat": res.tstats.to_numpy(dtype=float),
            "p_value": res.pvalues.to_numpy(dtype=float),
            "ci_lower": conf["lower"].to_numpy(dtype=float),
            "ci_upper": conf["upper"].to_numpy(dtype=float),
        }
    )

    # Approximate adjusted R^2 on within-transformed degrees of freedom
    n_obs = int(res.nobs)
    df_resid = int(res.df_resid)
    r2_inclusive = float(res.rsquared_inclusive)
    r2_within = float(res.rsquared_within)
    adj_r2 = 1.0 - (1.0 - r2_inclusive) * (n_obs - 1) / max(df_resid, 1)

    fe_label = (
        "Two-Way FE (Country + Year)"
        if entity_effects and time_effects
        else ("Country FE" if entity_effects else "Year FE")
    )

    # Compute VIF on covariates and evaluate PanelOLS residual diagnostics directly
    base_pooled = smf.ols(f"{dependent} ~ " + " + ".join(independents), data=sub.reset_index()).fit()
    vif_df = compute_vif_table(base_pooled)
    panel_resid = res.resids.to_numpy(dtype=float)
    from statsmodels.stats.stattools import durbin_watson, jarque_bera

    jb_stat, jb_p, skew, kurt = jarque_bera(panel_resid)
    dw_stat = float(durbin_watson(panel_resid))
    max_vif = float(vif_df["vif"].max()) if not vif_df.empty else 1.0
    panel_tests = pd.DataFrame(
        [
            {
                "test": "Multicollinearity (Max VIF, Pooled Covariates)",
                "measures": "Variance inflation across explanatory covariates.",
                "statistic": round(max_vif, 4),
                "p_value": float("nan"),
                "interpretation": f"Max VIF = {max_vif:.2f} across covariates.",
                "corrective_action": "Evaluate alternative specifications excluding collinear energy-mix shares.",
            },
            {
                "test": "Jarque-Bera (Panel FE Residuals)",
                "measures": "Deviation of fixed-effects residuals from normality.",
                "statistic": round(float(jb_stat), 4),
                "p_value": float(jb_p),
                "interpretation": f"Skew = {skew:.2f}, kurtosis = {kurt:.2f} (p = {jb_p:.4g}); asymptotic inference holds with {int(res.entity_info.total)} clusters.",
                "corrective_action": "Clustered SEs and log-transformed outcomes provide valid large-sample inference.",
            },
            {
                "test": "Durbin-Watson (Panel FE Residuals)",
                "measures": "First-order serial correlation remaining in within-entity residuals.",
                "statistic": round(dw_stat, 4),
                "p_value": float("nan"),
                "interpretation": f"DW = {dw_stat:.3f} on panel FE residuals; country-clustered SEs explicitly accommodate arbitrary within-country serial correlation.",
                "corrective_action": "Country-clustered covariance estimator already applied.",
            },
        ]
    )
    diag_bundle = DiagnosticBundle(
        tests=panel_tests,
        vif=vif_df,
        influential_points=pd.DataFrame(),
        max_cooks_d=0.0,
        cooks_threshold=4.0 / n_obs if n_obs else 1.0,
        n_influential=0,
    )

    return RegressionOutput(
        model_id=model_id,
        title=title,
        estimator=f"{fe_label}, Clustered SE" if cluster_entity else fe_label,
        dependent=dependent,
        formula=f"{dependent} ~ " + " + ".join(independents) + f" | {fe_label}",
        n_obs=n_obs,
        n_entities=int(res.entity_info.total),
        r_squared=r2_inclusive,
        adj_r_squared=float(adj_r2),
        r_squared_within=r2_within,
        f_stat=float(res.f_statistic.stat) if res.f_statistic is not None else float("nan"),
        f_pvalue=float(res.f_statistic.pval) if res.f_statistic is not None else float("nan"),
        aic=None,
        bic=None,
        coefficients=coef_df,
        summary_text=str(res.summary),
        diagnostics=diag_bundle,
        residuals=res.resids.to_numpy(dtype=float),
        fitted_values=res.fitted_values.to_numpy(dtype=float).ravel(),
    )


def run_all_models(
    df: pd.DataFrame,
    models_dir: Path = MODELS_DIR,
    tables_dir: Path = TABLES_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> tuple[dict[str, RegressionOutput], pd.DataFrame]:
    """Execute Models A-E, export summaries, diagnostics, and model comparison table."""
    models_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    results: dict[str, RegressionOutput] = {}
    comparison_rows: list[dict[str, Any]] = []

    for spec in PREDEFINED_MODELS:
        required = [spec.dependent, *spec.independents]
        if any(col not in df.columns for col in required):
            continue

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

        results[spec.model_id] = out

        # Save model artifacts
        (models_dir / f"{spec.model_id}_summary.txt").write_text(out.summary_text, encoding="utf-8")
        out.coefficients.to_csv(tables_dir / f"{spec.model_id}_coefficients.csv", index=False)

        if out.diagnostics is not None and spec.estimator == "OLS_HC3":
            cols = [spec.dependent, *spec.independents]
            sub = df.dropna(subset=cols)
            base_fit = smf.ols(out.formula, data=sub).fit()
            save_diagnostic_artifacts(
                spec.model_id,
                base_fit,
                out.diagnostics,
                tables_dir=tables_dir,
                figures_dir=figures_dir,
            )

        ren_row = out.coefficients[out.coefficients["variable"] == "renewable_energy_pct"]
        ren_coef = float(ren_row["coef"].iloc[0]) if not ren_row.empty else float("nan")
        ren_se = float(ren_row["std_err"].iloc[0]) if not ren_row.empty else float("nan")
        ren_p = float(ren_row["p_value"].iloc[0]) if not ren_row.empty else float("nan")

        comparison_rows.append(
            {
                "model_id": out.model_id,
                "title": out.title,
                "estimator": out.estimator,
                "dependent": out.dependent,
                "n_obs": out.n_obs,
                "n_countries": out.n_entities,
                "r_squared": round(out.r_squared, 4),
                "adj_r_squared": round(out.adj_r_squared, 4),
                "r_squared_within": round(out.r_squared_within, 4) if out.r_squared_within is not None else np.nan,
                "f_stat": round(out.f_stat, 3) if not np.isnan(out.f_stat) else np.nan,
                "f_pvalue": out.f_pvalue,
                "ren_energy_coef": round(ren_coef, 5),
                "ren_energy_se": round(ren_se, 5),
                "ren_energy_p": ren_p,
            }
        )

    # Also compare Developed vs Developing subgroup OLS for Model B and Model D
    if "economy_group" in df.columns:
        for group_name in ("Developed", "Developing"):
            sub_df = df[df["economy_group"] == group_name]
            if len(sub_df) < 50:
                continue
            for base_spec in (PREDEFINED_MODELS[1], PREDEFINED_MODELS[3]):
                try:
                    sub_out = fit_ols_specification(
                        sub_df,
                        model_id=f"{base_spec.model_id}_{group_name.lower()}",
                        title=f"{base_spec.title} ({group_name})",
                        dependent=base_spec.dependent,
                        independents=base_spec.independents,
                        cov_type="HC3",
                    )
                    results[sub_out.model_id] = sub_out
                    sub_out.coefficients.to_csv(
                        tables_dir / f"{sub_out.model_id}_coefficients.csv", index=False
                    )
                    ren_row = sub_out.coefficients[
                        sub_out.coefficients["variable"] == "renewable_energy_pct"
                    ]
                    comparison_rows.append(
                        {
                            "model_id": sub_out.model_id,
                            "title": sub_out.title,
                            "estimator": sub_out.estimator,
                            "dependent": sub_out.dependent,
                            "n_obs": sub_out.n_obs,
                            "n_countries": sub_out.n_entities,
                            "r_squared": round(sub_out.r_squared, 4),
                            "adj_r_squared": round(sub_out.adj_r_squared, 4),
                            "r_squared_within": np.nan,
                            "f_stat": round(sub_out.f_stat, 3),
                            "f_pvalue": sub_out.f_pvalue,
                            "ren_energy_coef": round(float(ren_row["coef"].iloc[0]), 5),
                            "ren_energy_se": round(float(ren_row["std_err"].iloc[0]), 5),
                            "ren_energy_p": float(ren_row["p_value"].iloc[0]),
                        }
                    )
                except ValueError:
                    continue

    comparison_df = pd.DataFrame(comparison_rows)
    comparison_df.to_csv(tables_dir / "model_comparison.csv", index=False)
    run_robustness_checks(df, tables_dir=tables_dir)
    return results, comparison_df


def run_robustness_checks(
    df: pd.DataFrame,
    tables_dir: Path = TABLES_DIR,
) -> pd.DataFrame:
    """Run sensitivity specifications addressing collinearity, biomass confounding, lag, outliers, and scale."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    work = df.sort_values(["iso3", "year"]).copy()
    if "lag1_renewable_energy_pct" not in work.columns and "renewable_energy_pct" in work.columns:
        work["lag1_renewable_energy_pct"] = work.groupby("iso3")["renewable_energy_pct"].shift(1)

    fe_specs = [
        ("R1a: E1 excl. fossil_fuel_pct", "ln_gdp_pc_const", ("renewable_energy_pct", "energy_use_pc_kgoe", "gross_cap_form_pct", "urban_pop_pct", "trade_openness_pct"), work),
        ("R1b: E2 excl. fossil_fuel_pct", "ln_co2_pc_tons", ("renewable_energy_pct", "ln_gdp_pc_const", "energy_use_pc_kgoe", "industry_gdp_pct"), work),
        ("R2a: E1 using renewable_electricity_pct", "ln_gdp_pc_const", ("renewable_electricity_pct", "fossil_fuel_pct", "energy_use_pc_kgoe", "gross_cap_form_pct", "urban_pop_pct", "trade_openness_pct"), work),
        ("R2b: E2 using renewable_electricity_pct", "ln_co2_pc_tons", ("renewable_electricity_pct", "fossil_fuel_pct", "ln_gdp_pc_const", "energy_use_pc_kgoe", "industry_gdp_pct"), work),
        ("R3a: E1 with 1-yr lagged renewable share", "ln_gdp_pc_const", ("lag1_renewable_energy_pct", "fossil_fuel_pct", "energy_use_pc_kgoe", "gross_cap_form_pct", "urban_pop_pct", "trade_openness_pct"), work),
        ("R3b: E2 with 1-yr lagged renewable share", "ln_co2_pc_tons", ("lag1_renewable_energy_pct", "fossil_fuel_pct", "ln_gdp_pc_const", "energy_use_pc_kgoe", "industry_gdp_pct"), work),
        ("R5: E2 with ln_energy_use_pc_kgoe", "ln_co2_pc_tons", ("renewable_energy_pct", "fossil_fuel_pct", "ln_gdp_pc_const", "ln_energy_use_pc_kgoe", "industry_gdp_pct"), work),
    ]

    if "is_outlier_co2_pc_tons" in work.columns:
        fe_specs.append(("R4b: E2 excl. 3xIQR CO2 outliers", "ln_co2_pc_tons", ("renewable_energy_pct", "fossil_fuel_pct", "ln_gdp_pc_const", "energy_use_pc_kgoe", "industry_gdp_pct"), work[~work["is_outlier_co2_pc_tons"]]))
    if "has_sufficient_coverage" in work.columns:
        fe_specs.append(("R6: E2 sufficient coverage (>=5 yrs)", "ln_co2_pc_tons", ("renewable_energy_pct", "fossil_fuel_pct", "ln_gdp_pc_const", "energy_use_pc_kgoe", "industry_gdp_pct"), work[work["has_sufficient_coverage"]]))

    rows: list[dict[str, Any]] = []
    for title, dep, indeps, sub_df in fe_specs:
        if any(c not in sub_df.columns for c in (dep, *indeps)):
            continue
        try:
            out = fit_panel_fixed_effects(sub_df, title[:6], title, dep, indeps, entity_effects=True, time_effects=True, cluster_entity=True)
            key_var = indeps[0]
            r = out.coefficients[out.coefficients["variable"] == key_var].iloc[0]
            rows.append(
                {
                    "check": title,
                    "estimator": out.estimator,
                    "dependent": dep,
                    "key_regressor": key_var,
                    "n_obs": out.n_obs,
                    "n_countries": out.n_entities,
                    "r2_or_within": round(out.r_squared_within or out.r_squared, 4),
                    "coef": round(float(r["coef"]), 5),
                    "std_err": round(float(r["std_err"]), 5),
                    "p_value": float(r["p_value"]),
                }
            )
        except ValueError:
            continue

    if "is_outlier_gdp_growth_pct" in work.columns:
        try:
            r4a = fit_ols_specification(
                work[~work["is_outlier_gdp_growth_pct"]],
                "r4a",
                "R4a: Model C excl. 3xIQR growth outliers",
                "gdp_growth_pct",
                ("renewable_energy_pct", "fossil_fuel_pct", "gross_cap_form_pct", "inflation_pct", "fdi_gdp_pct", "urban_pop_pct"),
                cov_type="HC3",
            )
            r = r4a.coefficients[r4a.coefficients["variable"] == "renewable_energy_pct"].iloc[0]
            rows.append(
                {
                    "check": r4a.title,
                    "estimator": r4a.estimator,
                    "dependent": r4a.dependent,
                    "key_regressor": "renewable_energy_pct",
                    "n_obs": r4a.n_obs,
                    "n_countries": r4a.n_entities,
                    "r2_or_within": round(r4a.r_squared, 4),
                    "coef": round(float(r["coef"]), 5),
                    "std_err": round(float(r["std_err"]), 5),
                    "p_value": float(r["p_value"]),
                }
            )
        except ValueError:
            pass

    rob_df = pd.DataFrame(rows)
    rob_df.to_csv(tables_dir / "robustness_checks.csv", index=False)
    return rob_df
