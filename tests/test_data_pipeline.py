"""Automated QA tests for data validation, merging, cleaning, and reproducibility."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.cleaner import clean_and_engineer_panel
from src.data.merger import merge_custom_csv
from src.data.validator import validate_panel_integrity, validate_wdi_payload


def _sample_merged_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "iso3": "IND",
                "country_name": "India",
                "region": "South Asia",
                "income_level": "Lower middle income",
                "economy_group": "Developing",
                "year": 2020,
                "renewable_energy_pct": 35.0,
                "fossil_fuel_pct": 72.0,
                "gdp_pc_const": 2000.0,
                "gdp_growth_pct": -5.8,
                "co2_pc_tons": 1.7,
                "energy_use_pc_kgoe": 650.0,
                "population": 1.39e9,
                "urban_pop_pct": 35.0,
            },
            {
                "iso3": "IND",
                "country_name": "India",
                "region": "South Asia",
                "income_level": "Lower middle income",
                "economy_group": "Developing",
                "year": 2020,  # duplicate row
                "renewable_energy_pct": 35.0,
                "fossil_fuel_pct": 72.0,
                "gdp_pc_const": 2000.0,
                "gdp_growth_pct": -5.8,
                "co2_pc_tons": 1.7,
                "energy_use_pc_kgoe": 650.0,
                "population": 1.39e9,
                "urban_pop_pct": 35.0,
            },
            {
                "iso3": "IND",
                "country_name": "India",
                "region": "South Asia",
                "income_level": "Lower middle income",
                "economy_group": "Developing",
                "year": 2021,
                "renewable_energy_pct": 36.5,
                "fossil_fuel_pct": 71.0,
                "gdp_pc_const": 2180.0,
                "gdp_growth_pct": 9.1,
                "co2_pc_tons": 1.9,
                "energy_use_pc_kgoe": 690.0,
                "population": 1.40e9,
                "urban_pop_pct": 35.4,
            },
            {
                "iso3": "DEU",
                "country_name": "Germany",
                "region": "Europe & Central Asia",
                "income_level": "High income",
                "economy_group": "Developed",
                "year": 2021,
                "renewable_energy_pct": 18.5,
                "fossil_fuel_pct": 78.0,
                "gdp_pc_const": 42000.0,
                "gdp_growth_pct": 3.2,
                "co2_pc_tons": 0.0,  # zero CO2 tests safe log -> NaN
                "energy_use_pc_kgoe": 3200.0,
                "population": 8.32e7,
                "urban_pop_pct": 77.5,
            },
        ]
    )


def test_validate_wdi_payload_accepts_valid_and_rejects_errors() -> None:
    meta, rows = validate_wdi_payload([{"pages": 1}, [{"countryiso3code": "IND", "value": 10.5}]])
    assert meta["pages"] == 1
    assert len(rows) == 1

    with pytest.raises(ValueError, match="API error payload"):
        validate_wdi_payload([{"message": [{"id": "120", "value": "Invalid value"}]}])


def test_clean_panel_deduplicates_engineers_features_and_validates() -> None:
    raw = _sample_merged_df()
    cleaned, audit = clean_and_engineer_panel(raw)

    assert audit.duplicates_removed == 1
    assert len(cleaned) == 3
    assert cleaned.duplicated(subset=["iso3", "year"]).sum() == 0
    assert audit.validation_result["is_valid"] is True
    assert pd.api.types.is_integer_dtype(cleaned["year"])

    # Zero CO2 should safely produce NaN in ln_co2_pc_tons rather than -inf
    deu_row = cleaned[cleaned["iso3"] == "DEU"].iloc[0]
    assert pd.isna(deu_row["ln_co2_pc_tons"])

    # Engineered columns exist and match expected calculations
    ind_2021 = cleaned[(cleaned["iso3"] == "IND") & (cleaned["year"] == 2021)].iloc[0]
    assert np.isclose(ind_2021["renewable_minus_fossil_pp"], 36.5 - 71.0)
    assert np.isclose(ind_2021["gdp_pc_growth_calc"], 9.0)


def test_cleaning_reproducibility_and_percentage_bounds() -> None:
    raw = _sample_merged_df()
    raw.loc[2, "renewable_energy_pct"] = 125.0  # impossible share > 100%

    c1, _ = clean_and_engineer_panel(raw)
    c2, _ = clean_and_engineer_panel(raw)

    pd.testing.assert_frame_equal(c1, c2)
    ind_2021 = c1[(c1["iso3"] == "IND") & (c1["year"] == 2021)].iloc[0]
    assert pd.isna(ind_2021["renewable_energy_pct"])


def test_validate_panel_integrity_detects_bad_percentages() -> None:
    bad_df = _sample_merged_df().drop_duplicates(subset=["iso3", "year"])
    bad_df.loc[0, "urban_pop_pct"] = -5.0
    res = validate_panel_integrity(bad_df)
    assert res["is_valid"] is False
    assert "urban_pop_pct" in res["out_of_range_percentages"]


def test_merge_custom_csv_aligns_on_iso3_and_year() -> None:
    base, _ = clean_and_engineer_panel(_sample_merged_df())
    extra = pd.DataFrame(
        [
            {"country_code": "ind", "yr": 2021, "policy_score": 0.75},
            {"country_code": "DEU", "yr": 2021, "policy_score": 0.90},
        ]
    )
    merged = merge_custom_csv(base, extra, iso_col="country_code", year_col="yr")
    assert "policy_score" in merged.columns
    assert np.isclose(
        merged.loc[(merged["iso3"] == "IND") & (merged["year"] == 2021), "policy_score"].iloc[0],
        0.75,
    )


def test_lag_does_not_leak_across_countries_and_handles_missing_optional_cols() -> None:
    raw = _sample_merged_df().drop(columns=["energy_use_pc_kgoe"])
    cleaned, audit = clean_and_engineer_panel(raw)
    assert audit.validation_result["is_valid"] is True
    assert "ln_energy_use_pc_kgoe" not in cleaned.columns

    # First year for each country must have NaN lag1_renewable_energy_pct (no cross-country bleed)
    deu_2021 = cleaned[(cleaned["iso3"] == "DEU") & (cleaned["year"] == 2021)].iloc[0]
    ind_2020 = cleaned[(cleaned["iso3"] == "IND") & (cleaned["year"] == 2020)].iloc[0]
    ind_2021 = cleaned[(cleaned["iso3"] == "IND") & (cleaned["year"] == 2021)].iloc[0]
    assert pd.isna(deu_2021["lag1_renewable_energy_pct"])
    assert pd.isna(ind_2020["lag1_renewable_energy_pct"])
    assert np.isclose(ind_2021["lag1_renewable_energy_pct"], 35.0)
