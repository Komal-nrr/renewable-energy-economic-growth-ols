"""Automated QA tests for OLS, HC3 SEs, Panel Fixed Effects, and diagnostics."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.analysis.regression import (
    fit_ols_specification,
    fit_panel_fixed_effects,
    run_robustness_checks,
)


def _make_known_dgp_panel(n_countries: int = 20, n_years: int = 10) -> pd.DataFrame:
    """Synthetic panel with known slopes, entity fixed effects, and heteroskedastic noise."""
    rng = np.random.default_rng(123)
    rows = []
    year_effects = {2010 + y: 0.02 * y for y in range(n_years)}

    for i in range(n_countries):
        iso3 = f"C{i:02d}"
        entity_fe = rng.normal(0.0, 1.0)
        for y in range(2010, 2010 + n_years):
            yr = y
            ren = rng.uniform(5.0, 65.0) + 0.5 * entity_fe
            fossil = 85.0 - 0.6 * ren + rng.normal(0, 2.0)
            energy = 1200.0 + 30.0 * ren + rng.normal(0, 50.0)
            inv = rng.uniform(15.0, 35.0)
            # Heteroskedastic noise proportional to renewable share
            noise = rng.normal(0.0, 0.03 * (1.0 + ren / 20.0))
            # True DGP: y = entity_fe + year_fe - 0.02 * ren + 0.01 * inv + noise
            ln_co2 = 1.5 + entity_fe + year_effects[yr] - 0.02 * ren + 0.01 * inv + noise
            rows.append(
                {
                    "iso3": iso3,
                    "country_name": f"Country {i}",
                    "year": yr,
                    "renewable_energy_pct": ren,
                    "fossil_fuel_pct": fossil,
                    "energy_use_pc_kgoe": energy,
                    "gross_cap_form_pct": inv,
                    "ln_co2_pc_tons": ln_co2,
                    # Exact collinear column for VIF verification
                    "ren_plus_const": ren * 2.0 + rng.normal(0, 0.01),
                }
            )
    df = pd.DataFrame(rows)
    df.loc[0, "gross_cap_form_pct"] = np.nan  # ensure missing rows drop cleanly
    return df


def test_ols_recovers_coefficients_intervals_and_robust_ses() -> None:
    df = _make_known_dgp_panel()
    out_hc3 = fit_ols_specification(
        df,
        model_id="test_ols",
        title="Test OLS",
        dependent="ln_co2_pc_tons",
        independents=("renewable_energy_pct", "gross_cap_form_pct"),
        cov_type="HC3",
    )
    out_classic = fit_ols_specification(
        df,
        model_id="test_ols_classic",
        title="Test OLS Classic",
        dependent="ln_co2_pc_tons",
        independents=("renewable_energy_pct", "gross_cap_form_pct"),
        cov_type="nonrobust",
    )

    assert out_hc3.n_obs == len(df) - 1
    assert np.all(np.isfinite(out_hc3.coefficients["coef"]))
    assert "Intercept" in set(out_hc3.coefficients["variable"])

    # Confidence intervals strictly bracket point estimates
    assert (out_hc3.coefficients["ci_lower"] < out_hc3.coefficients["coef"]).all()
    assert (out_hc3.coefficients["ci_upper"] > out_hc3.coefficients["coef"]).all()

    # HC3 standard errors differ from classical nonrobust standard errors
    assert not np.allclose(
        out_hc3.coefficients["std_err"].to_numpy(),
        out_classic.coefficients["std_err"].to_numpy(),
    )

    # Diagnostics populated
    assert out_hc3.diagnostics is not None
    assert len(out_hc3.diagnostics.tests) == 6
    assert out_hc3.diagnostics.max_cooks_d > 0


def test_vif_flags_collinearity() -> None:
    df = _make_known_dgp_panel()
    out = fit_ols_specification(
        df,
        model_id="test_vif",
        title="Test VIF",
        dependent="ln_co2_pc_tons",
        independents=("renewable_energy_pct", "ren_plus_const"),
        cov_type="HC3",
    )
    assert out.diagnostics is not None
    assert (out.diagnostics.vif["vif"] > 100).all()


def test_panel_fixed_effects_recovers_true_within_slope() -> None:
    df = _make_known_dgp_panel(n_countries=25, n_years=10)
    fe_out = fit_panel_fixed_effects(
        df,
        model_id="test_fe",
        title="Test Two-Way FE",
        dependent="ln_co2_pc_tons",
        independents=("renewable_energy_pct", "gross_cap_form_pct"),
        entity_effects=True,
        time_effects=True,
        cluster_entity=True,
    )

    ren_coef = float(
        fe_out.coefficients.loc[
            fe_out.coefficients["variable"] == "renewable_energy_pct", "coef"
        ].iloc[0]
    )
    # True slope in DGP is -0.02
    assert abs(ren_coef - (-0.02)) < 0.005
    assert fe_out.r_squared_within is not None and fe_out.r_squared_within > 0.7
    assert fe_out.diagnostics is not None and len(fe_out.diagnostics.tests) == 3


def test_insufficient_observations_and_missing_panel_keys_raise() -> None:
    df = _make_known_dgp_panel(n_countries=2, n_years=2)
    with pytest.raises(ValueError, match="Insufficient complete observations"):
        fit_ols_specification(
            df.head(3),
            model_id="small",
            title="Small OLS",
            dependent="ln_co2_pc_tons",
            independents=("renewable_energy_pct", "gross_cap_form_pct"),
        )

    with pytest.raises(ValueError, match="requires 'iso3' and 'year'"):
        fit_panel_fixed_effects(
            df.drop(columns=["iso3"]),
            model_id="no_keys",
            title="Missing Keys",
            dependent="ln_co2_pc_tons",
            independents=("renewable_energy_pct",),
        )


def test_robustness_checks_run_on_synthetic_panel(tmp_path) -> None:
    rng = np.random.default_rng(77)
    df = _make_known_dgp_panel(n_countries=15, n_years=8)
    df["ln_gdp_pc_const"] = 8.0 + 0.01 * df["gross_cap_form_pct"] + rng.normal(0, 0.3, len(df))
    df["ln_energy_use_pc_kgoe"] = np.log(df["energy_use_pc_kgoe"])
    df["renewable_electricity_pct"] = df["renewable_energy_pct"] * 0.8 + rng.normal(0, 3.0, len(df))
    df["urban_pop_pct"] = 55.0 + rng.uniform(-15, 25, len(df))
    df["trade_openness_pct"] = 70.0 + rng.uniform(-25, 45, len(df))
    df["industry_gdp_pct"] = 25.0 + rng.uniform(-8, 12, len(df))

    rob = run_robustness_checks(df, tables_dir=tmp_path)
    assert not rob.empty
    assert (tmp_path / "robustness_checks.csv").exists()
    assert np.all(np.isfinite(rob["coef"]))
