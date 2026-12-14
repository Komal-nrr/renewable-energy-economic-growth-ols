"""Statistical diagnostics for OLS regression models (VIF, BP, JB, DW, RESET, Cook's D)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan, linear_reset
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson, jarque_bera

from src.config import FIGURES_DIR, TABLES_DIR


@dataclass
class DiagnosticBundle:
    """Structured diagnostic test outputs, VIF table, and Cook's distance summary."""

    tests: pd.DataFrame
    vif: pd.DataFrame
    influential_points: pd.DataFrame
    max_cooks_d: float
    cooks_threshold: float
    n_influential: int


def compute_vif_table(base_model: sm.regression.linear_model.RegressionResultsWrapper) -> pd.DataFrame:
    """Compute Variance Inflation Factor for each non-intercept regressor."""
    exog = base_model.model.exog
    names = base_model.model.exog_names
    rows = []
    for idx, name in enumerate(names):
        if name.lower() in {"intercept", "const"}:
            continue
        vif_val = float(variance_inflation_factor(exog, idx))
        if vif_val < 5:
            severity = "Low (<5)"
        elif vif_val < 10:
            severity = "Moderate (5-10)"
        else:
            severity = "High (>=10)"
        rows.append({"variable": name, "vif": round(vif_val, 3), "concern": severity})
    return pd.DataFrame(rows)


def run_ols_diagnostics(
    base_model: sm.regression.linear_model.RegressionResultsWrapper,
    source_df: pd.DataFrame | None = None,
) -> DiagnosticBundle:
    """Execute full suite of OLS assumption and influence diagnostics."""
    resid = np.asarray(base_model.resid, dtype=float)
    exog = np.asarray(base_model.model.exog, dtype=float)
    n_obs = len(resid)

    # 1. Multicollinearity (VIF)
    vif_df = compute_vif_table(base_model)
    max_vif = float(vif_df["vif"].max()) if not vif_df.empty else 1.0

    # 2. Heteroskedasticity (Breusch-Pagan)
    bp_stat, bp_p, _, _ = het_breuschpagan(resid, exog)

    # 3. Normality (Jarque-Bera)
    jb_stat, jb_p, skew, kurt = jarque_bera(resid)

    # 4. Autocorrelation (Durbin-Watson)
    dw_stat = float(durbin_watson(resid))

    # 5. Specification / Nonlinearity (Ramsey RESET)
    reset_res = linear_reset(base_model, power=2, use_f=True)
    reset_stat = float(reset_res.fvalue)
    reset_p = float(reset_res.pvalue)

    # 6. Cook's Distance influence diagnostics
    influence = base_model.get_influence()
    cooks_d, _ = influence.cooks_distance
    cooks_d = np.asarray(cooks_d, dtype=float)
    cooks_threshold = 4.0 / n_obs if n_obs > 0 else 1.0
    influential_mask = cooks_d > cooks_threshold
    n_influential = int(influential_mask.sum())
    max_cooks = float(np.nanmax(cooks_d)) if n_obs > 0 else 0.0

    infl_rows = pd.DataFrame({"row_index": base_model.model.data.row_labels, "cooks_d": cooks_d})
    if source_df is not None and {"iso3", "country_name", "year"}.issubset(source_df.columns):
        meta = source_df.loc[base_model.model.data.row_labels, ["iso3", "country_name", "year"]].reset_index(drop=True)
        infl_rows = pd.concat([meta, infl_rows.reset_index(drop=True)], axis=1)
    infl_rows = infl_rows.sort_values("cooks_d", ascending=False).head(15).reset_index(drop=True)

    # Interpret each test strictly from observed values
    bp_interp = (
        f"Rejects homoskedasticity (p = {bp_p:.4g} < 0.05); error variance is non-constant across observations."
        if bp_p < 0.05
        else f"Fails to reject homoskedasticity (p = {bp_p:.4g} >= 0.05)."
    )
    jb_interp = (
        f"Rejects exact residual normality (p = {jb_p:.4g}, skew={skew:.2f}, kurt={kurt:.2f}). In large samples (n={n_obs}), OLS inference remains asymptotically valid, though extreme observations merit inspection."
        if jb_p < 0.05
        else f"Consistent with residual normality (p = {jb_p:.4g} >= 0.05)."
    )
    if dw_stat < 1.5:
        dw_interp = f"DW = {dw_stat:.3f} (< 1.5) indicates positive serial correlation across consecutive rows (typical in country-year panels)."
    elif dw_stat > 2.5:
        dw_interp = f"DW = {dw_stat:.3f} (> 2.5) indicates negative serial correlation."
    else:
        dw_interp = f"DW = {dw_stat:.3f} is close to 2.0, suggesting limited first-order autocorrelation."

    reset_interp = (
        f"Rejects linear functional form (p = {reset_p:.4g} < 0.05); suggests omitted nonlinearities, interactions, or unobserved heterogeneity."
        if reset_p < 0.05
        else f"No strong evidence of functional-form misspecification (p = {reset_p:.4g} >= 0.05)."
    )

    vif_interp = (
        f"Max VIF = {max_vif:.2f} (>= 10), indicating substantial multicollinearity."
        if max_vif >= 10
        else (
            f"Max VIF = {max_vif:.2f} (5–10), indicating moderate collinearity."
            if max_vif >= 5
            else f"Max VIF = {max_vif:.2f} (< 5), indicating low multicollinearity among regressors."
        )
    )

    tests_df = pd.DataFrame(
        [
            {
                "test": "Multicollinearity (Max VIF)",
                "measures": "Degree to which regressors are linearly predicted by other regressors (variance inflation).",
                "statistic": round(max_vif, 4),
                "p_value": float("nan"),
                "interpretation": vif_interp,
                "corrective_action": "Remove redundant energy-share predictors if VIF >= 10, or interpret correlated controls jointly.",
            },
            {
                "test": "Breusch-Pagan",
                "measures": "Whether residual variance depends linearly on the explanatory variables (heteroskedasticity).",
                "statistic": round(float(bp_stat), 4),
                "p_value": float(bp_p),
                "interpretation": bp_interp,
                "corrective_action": "Use HC3 heteroskedasticity-robust SEs for pooled OLS or country-clustered SEs for panel models.",
            },
            {
                "test": "Jarque-Bera",
                "measures": "Deviation of residuals from normal skewness (0) and kurtosis (3).",
                "statistic": round(float(jb_stat), 4),
                "p_value": float(jb_p),
                "interpretation": jb_interp,
                "corrective_action": "Apply log transforms to skewed level outcomes (GDP, CO2) and verify sensitivity to high-leverage outliers.",
            },
            {
                "test": "Durbin-Watson",
                "measures": "First-order serial correlation in regression residuals (2.0 = no autocorrelation).",
                "statistic": round(dw_stat, 4),
                "p_value": float("nan"),
                "interpretation": dw_interp,
                "corrective_action": "Cluster standard errors at the country level in panel models (Model E) to allow arbitrary within-country correlation.",
            },
            {
                "test": "Ramsey RESET (power=2)",
                "measures": "Whether nonlinear combinations of fitted values help explain the dependent variable.",
                "statistic": round(reset_stat, 4),
                "p_value": float(reset_p),
                "interpretation": reset_interp,
                "corrective_action": "Evaluate log-linear/quadratic specifications and country/year fixed effects to absorb structural heterogeneity.",
            },
            {
                "test": "Cook's Distance (Influence)",
                "measures": "Combined leverage and residual size measuring how much each observation shifts fitted coefficients.",
                "statistic": round(max_cooks, 6),
                "p_value": float("nan"),
                "interpretation": f"Max Cook's D = {max_cooks:.4f}; {n_influential} of {n_obs} observations exceed 4/n ({cooks_threshold:.4f}).",
                "corrective_action": "Inspect top influential country-years and run sensitivity regressions rather than blindly deleting valid economies.",
            },
        ]
    )

    return DiagnosticBundle(
        tests=tests_df,
        vif=vif_df,
        influential_points=infl_rows,
        max_cooks_d=max_cooks,
        cooks_threshold=cooks_threshold,
        n_influential=n_influential,
    )


def save_diagnostic_artifacts(
    model_name: str,
    base_model: sm.regression.linear_model.RegressionResultsWrapper,
    bundle: DiagnosticBundle,
    tables_dir: Path = TABLES_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> None:
    """Save diagnostic tables and 3-panel plot (Residuals vs Fitted, Q-Q, Cook's Distance)."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    bundle.tests.to_csv(tables_dir / f"{model_name}_diagnostics.csv", index=False)
    bundle.vif.to_csv(tables_dir / f"{model_name}_vif.csv", index=False)
    bundle.influential_points.to_csv(tables_dir / f"{model_name}_influential_points.csv", index=False)

    fitted = np.asarray(base_model.fittedvalues, dtype=float)
    resid = np.asarray(base_model.resid, dtype=float)
    cooks_d, _ = base_model.get_influence().cooks_distance

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))

    axes[0].scatter(fitted, resid, alpha=0.4, s=18, color="#1f7a5c")
    axes[0].axhline(0, color="#dc2626", linestyle="--", linewidth=1.2)
    axes[0].set_title(f"{model_name}: Residuals vs Fitted")
    axes[0].set_xlabel("Fitted Values")
    axes[0].set_ylabel("Residuals")

    sm.qqplot(resid, line="45", fit=True, ax=axes[1])
    axes[1].set_title(f"{model_name}: Normal Q-Q Plot")

    axes[2].stem(np.arange(len(cooks_d)), cooks_d, markerfmt=",", linefmt="#374151", basefmt=" ")
    axes[2].axhline(bundle.cooks_threshold, color="#dc2626", linestyle="--", linewidth=1.1, label=f"4/n = {bundle.cooks_threshold:.4f}")
    axes[2].set_title(f"{model_name}: Cook's Distance")
    axes[2].set_xlabel("Observation Index")
    axes[2].set_ylabel("Cook's D")
    axes[2].legend(loc="upper right")

    fig.tight_layout()
    fig.savefig(figures_dir / f"{model_name}_diagnostics.png", dpi=200)
    plt.close(fig)
