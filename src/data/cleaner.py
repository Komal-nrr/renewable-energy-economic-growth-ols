"""Reproducible data cleaning, missingness analysis, and feature engineering."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    DATA_INTERIM_DIR,
    DATA_PROCESSED_DIR,
    DOCS_DIR,
    FINAL_PANEL_FILENAME,
    INDICATOR_BY_COLUMN,
    MERGED_INTERIM_FILENAME,
)
from src.data.validator import validate_panel_integrity


@dataclass
class CleaningAudit:
    """Summary of transformations and data quality checks during cleaning."""

    raw_rows: int
    raw_countries: int
    duplicates_removed: int
    cleaned_rows: int
    cleaned_countries: int
    year_min: int | None
    year_max: int | None
    missing_by_indicator: pd.DataFrame
    low_coverage_countries: pd.DataFrame
    outlier_summary: dict[str, int]
    missing_strategy_comparison: pd.DataFrame
    validation_result: dict[str, Any]


def classify_renewable_adoption(pct: float) -> str | float:
    """Categorize renewable energy share (% of final energy) into interpretable tiers."""
    if pd.isna(pct):
        return np.nan
    if pct < 15.0:
        return "Low (<15%)"
    if pct < 35.0:
        return "Moderate (15-35%)"
    if pct < 60.0:
        return "High (35-60%)"
    return "Very High (>=60%)"


def safe_log(series: pd.Series) -> pd.Series:
    """Compute natural log for strictly positive values; return NaN otherwise."""
    numeric = pd.to_numeric(series, errors="coerce")
    return np.log(numeric.where(numeric > 0))


def flag_iqr_outliers(series: pd.Series, k: float = 3.0) -> pd.Series:
    """Flag extreme outliers using 3*IQR rule without deleting observations."""
    numeric = pd.to_numeric(series, errors="coerce")
    q1 = numeric.quantile(0.25)
    q3 = numeric.quantile(0.75)
    iqr = q3 - q1
    if pd.isna(iqr) or iqr == 0:
        return pd.Series(False, index=series.index)
    lower = q1 - k * iqr
    upper = q3 + k * iqr
    return (numeric < lower) | (numeric > upper)


def compute_missing_summary(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Calculate missing counts, percentages, and country coverage for each indicator."""
    rows = []
    total = len(df)
    for col in columns:
        if col not in df.columns:
            continue
        non_null = int(df[col].notna().sum())
        missing = total - non_null
        countries = int(df.loc[df[col].notna(), "iso3"].nunique()) if "iso3" in df.columns else 0
        spec = INDICATOR_BY_COLUMN.get(col)
        rows.append(
            {
                "column": col,
                "label": spec.label if spec else col,
                "unit": spec.unit if spec else "",
                "non_null": non_null,
                "missing": missing,
                "missing_pct": round((missing / total * 100), 2) if total else 0.0,
                "countries_covered": countries,
            }
        )
    return pd.DataFrame(rows).sort_values("missing_pct", ascending=False).reset_index(drop=True)


def clean_and_engineer_panel(
    raw_df: pd.DataFrame,
    min_core_years: int = 5,
) -> tuple[pd.DataFrame, CleaningAudit]:
    """Clean merged panel data, flag quality issues, and engineer econometric features."""
    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    raw_rows = int(len(df))
    raw_countries = int(df["iso3"].nunique()) if "iso3" in df.columns else 0

    # 1. Standardize identifiers & coerce types
    df["iso3"] = df["iso3"].astype(str).str.strip().str.upper()
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df = df.dropna(subset=["iso3", "year"]).copy()
    df["year"] = df["year"].astype(int)

    # 2. Remove duplicate (iso3, year) rows
    before_dedup = len(df)
    df = df.sort_values(["iso3", "year"]).drop_duplicates(subset=["iso3", "year"], keep="first")
    duplicates_removed = int(before_dedup - len(df))

    # 3. Coerce numeric indicator columns
    indicator_cols = [spec.column for spec in INDICATOR_BY_COLUMN.values() if spec.column in df.columns]
    for col in indicator_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 4. Validate bounded percentage variables (set impossible <0 or >100 share values to NaN if any)
    for col, spec in INDICATOR_BY_COLUMN.items():
        if spec.is_percentage and col in df.columns:
            invalid_mask = (df[col] < 0) | (df[col] > 100)
            if invalid_mask.any():
                df.loc[invalid_mask, col] = np.nan

    # Drop completely empty rows (all indicators NaN)
    df = df.dropna(subset=indicator_cols, how="all").reset_index(drop=True)

    # Ensure economy_group exists
    if "economy_group" not in df.columns:
        if "income_level" in df.columns:
            df["economy_group"] = np.where(
                df["income_level"] == "High income", "Developed", "Developing"
            )
        else:
            df["economy_group"] = "Unknown"

    # 5. Missingness & coverage diagnostics
    missing_df = compute_missing_summary(df, indicator_cols)

    core_cols = [c for c in ("gdp_pc_const", "renewable_energy_pct", "co2_pc_tons") if c in df.columns]
    if core_cols:
        country_cov = (
            df.assign(_has_core=df[core_cols].notna().all(axis=1))
            .groupby(["iso3", "country_name"], dropna=False)["_has_core"]
            .sum()
            .reset_index(name="complete_core_years")
        )
        low_cov = country_cov[country_cov["complete_core_years"] < min_core_years].sort_values(
            "complete_core_years"
        )
        low_cov_set = set(low_cov["iso3"])
        df["has_sufficient_coverage"] = ~df["iso3"].isin(low_cov_set)
    else:
        low_cov = pd.DataFrame(columns=["iso3", "country_name", "complete_core_years"])
        df["has_sufficient_coverage"] = True

    # 6. Outlier flags (retained in dataset, flagged for sensitivity checks)
    outlier_cols = [
        c
        for c in ("gdp_growth_pct", "inflation_pct", "fdi_gdp_pct", "co2_pc_tons", "gdp_pc_const")
        if c in df.columns
    ]
    outlier_summary: dict[str, int] = {}
    for col in outlier_cols:
        flag_col = f"is_outlier_{col}"
        df[flag_col] = flag_iqr_outliers(df[col], k=3.0)
        outlier_summary[col] = int(df[flag_col].sum())

    # 7. Feature engineering (sorted by country-year)
    df = df.sort_values(["iso3", "year"]).reset_index(drop=True)

    if "gdp_pc_const" in df.columns:
        df["ln_gdp_pc_const"] = safe_log(df["gdp_pc_const"])
        df["gdp_pc_growth_calc"] = df.groupby("iso3")["gdp_pc_const"].pct_change(fill_method=None) * 100
        df["yoy_gdp_pc_const"] = df.groupby("iso3")["gdp_pc_const"].diff()

    if "co2_pc_tons" in df.columns:
        df["ln_co2_pc_tons"] = safe_log(df["co2_pc_tons"])
        pos_co2 = df["co2_pc_tons"].where(df["co2_pc_tons"] > 0)
        df["co2_pc_growth"] = pos_co2.groupby(df["iso3"]).pct_change(fill_method=None) * 100
        df["yoy_co2_pc_tons"] = df.groupby("iso3")["co2_pc_tons"].diff()

    if "energy_use_pc_kgoe" in df.columns:
        df["ln_energy_use_pc_kgoe"] = safe_log(df["energy_use_pc_kgoe"])
        df["yoy_energy_use_pc_kgoe"] = df.groupby("iso3")["energy_use_pc_kgoe"].diff()

    if "population" in df.columns:
        df["ln_population"] = safe_log(df["population"])

    if "renewable_energy_pct" in df.columns:
        df["renewable_category"] = df["renewable_energy_pct"].apply(classify_renewable_adoption)
        df["lag1_renewable_energy_pct"] = df.groupby("iso3")["renewable_energy_pct"].shift(1)
        df["yoy_renewable_energy_pct"] = df.groupby("iso3")["renewable_energy_pct"].diff()
        pos_ren = df["renewable_energy_pct"].where(df["renewable_energy_pct"] > 0)
        df["renewable_energy_growth"] = pos_ren.groupby(df["iso3"]).pct_change(fill_method=None) * 100

    if "fossil_fuel_pct" in df.columns:
        df["yoy_fossil_fuel_pct"] = df.groupby("iso3")["fossil_fuel_pct"].diff()

    if {"renewable_energy_pct", "fossil_fuel_pct"}.issubset(df.columns):
        df["renewable_minus_fossil_pp"] = df["renewable_energy_pct"] - df["fossil_fuel_pct"]
        df["renewable_to_fossil_ratio"] = np.where(
            df["fossil_fuel_pct"] > 0,
            df["renewable_energy_pct"] / df["fossil_fuel_pct"],
            np.nan,
        )

    # 8. Missing-data strategy comparison (Complete-case vs 1-step forward fill vs linear interp)
    strategy_rows = []
    if core_cols:
        complete_raw = int(df[core_cols].notna().all(axis=1).sum())
        ffill_limited = int(df.groupby("iso3")[core_cols].ffill(limit=1).notna().all(axis=1).sum())
        interp_within = int(
            df.groupby("iso3")[core_cols]
            .apply(lambda g: g.interpolate(method="linear", limit=2, limit_area="inside"))
            .notna()
            .all(axis=1)
            .sum()
        )
        strategy_rows = [
            {
                "strategy": "Complete-case (no imputation, primary analysis)",
                "usable_rows": complete_raw,
                "pct_of_panel": round(complete_raw / len(df) * 100, 2) if len(df) else 0.0,
                "notes": "Preserves observed variation without introducing synthetic serial correlation.",
            },
            {
                "strategy": "Country-level 1-year forward fill (comparison only)",
                "usable_rows": ffill_limited,
                "pct_of_panel": round(ffill_limited / len(df) * 100, 2) if len(df) else 0.0,
                "notes": "Would assume zero YoY change across 1-year gaps; not applied to primary data.",
            },
            {
                "strategy": "Bounded within-country interpolation (limit=2, comparison only)",
                "usable_rows": interp_within,
                "pct_of_panel": round(interp_within / len(df) * 100, 2) if len(df) else 0.0,
                "notes": "Would smooth shocks across missing years; not applied to primary data.",
            },
        ]
    strategy_df = pd.DataFrame(strategy_rows)

    validation_result = validate_panel_integrity(df)

    audit = CleaningAudit(
        raw_rows=raw_rows,
        raw_countries=raw_countries,
        duplicates_removed=duplicates_removed,
        cleaned_rows=int(len(df)),
        cleaned_countries=int(df["iso3"].nunique()),
        year_min=int(df["year"].min()) if len(df) else None,
        year_max=int(df["year"].max()) if len(df) else None,
        missing_by_indicator=missing_df,
        low_coverage_countries=low_cov,
        outlier_summary=outlier_summary,
        missing_strategy_comparison=strategy_df,
        validation_result=validation_result,
    )
    return df, audit


def write_cleaning_report(audit: CleaningAudit, output_path: Path | None = None) -> Path:
    """Write a transparent Markdown report documenting cleaning steps and missingness."""
    target = output_path or (DOCS_DIR / "data_cleaning_report.md")
    target.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Data Cleaning & Feature Engineering Report",
        "",
        "## 1. Panel Summary",
        f"- **Raw merged rows**: {audit.raw_rows:,} across {audit.raw_countries} economies",
        f"- **Duplicate (iso3, year) rows removed**: {audit.duplicates_removed:,}",
        f"- **Cleaned panel rows**: {audit.cleaned_rows:,} across {audit.cleaned_countries} economies",
        f"- **Year coverage**: {audit.year_min}–{audit.year_max}",
        f"- **Integrity validation passed**: {audit.validation_result['is_valid']}",
        "",
        "## 2. Missingness by Indicator",
        "",
        "| Column | Indicator | Unit | Non-Null | Missing % | Countries |",
        "|---|---|---|---:|---:|---:|",
    ]
    for _, row in audit.missing_by_indicator.iterrows():
        lines.append(
            f"| `{row['column']}` | {row['label']} | {row['unit']} | {int(row['non_null']):,} | {row['missing_pct']:.2f}% | {int(row['countries_covered'])} |"
        )

    lines.extend(
        [
            "",
            "## 3. Missing-Data Strategy Comparison (Core Variables)",
            "",
            "| Strategy | Usable Rows | % of Cleaned Panel | Methodological Note |",
            "|---|---:|---:|---|",
        ]
    )
    for _, row in audit.missing_strategy_comparison.iterrows():
        lines.append(
            f"| {row['strategy']} | {int(row['usable_rows']):,} | {row['pct_of_panel']:.2f}% | {row['notes']} |"
        )

    lines.extend(
        [
            "",
            "## 4. Country Historical Coverage",
            f"- Countries/territories with fewer than 5 complete core observations (`gdp_pc_const`, `renewable_energy_pct`, `co2_pc_tons`): **{len(audit.low_coverage_countries)}** (flagged via `has_sufficient_coverage = False` rather than silently dropped).",
            "",
            "## 5. Outlier Flags (3×IQR Rule — Retained in Dataset)",
            "",
        ]
    )
    for col, count in audit.outlier_summary.items():
        lines.append(f"- `{col}`: {count:,} observations flagged (`is_outlier_{col}`)")

    lines.extend(
        [
            "",
            "## 6. Engineered Features",
            "- **Log transforms** (strictly positive values only; non-positive set to `NaN`): `ln_gdp_pc_const`, `ln_co2_pc_tons`, `ln_energy_use_pc_kgoe`, `ln_population`",
            "- **Growth & YoY dynamics**: `gdp_pc_growth_calc`, `co2_pc_growth`, `renewable_energy_growth`, `yoy_gdp_pc_const`, `yoy_co2_pc_tons`, `yoy_renewable_energy_pct`, `yoy_fossil_fuel_pct`, `yoy_energy_use_pc_kgoe`",
            "- **Categorical & mix metrics**: `renewable_category` (`Low (<15%)`, `Moderate (15-35%)`, `High (35-60%)`, `Very High (>=60%)`), `renewable_minus_fossil_pp`, `renewable_to_fossil_ratio`",
        ]
    )

    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def run_cleaning_pipeline(
    interim_path: Path | None = None,
    output_path: Path | None = None,
) -> tuple[pd.DataFrame, CleaningAudit]:
    """Load merged interim panel, clean & engineer features, save CSV and report."""
    src_path = interim_path or (DATA_INTERIM_DIR / MERGED_INTERIM_FILENAME)
    if not src_path.exists():
        raise FileNotFoundError(f"Merged interim dataset not found at {src_path}.")

    raw_df = pd.read_csv(src_path)
    cleaned_df, audit = clean_and_engineer_panel(raw_df)

    dst_path = output_path or (DATA_PROCESSED_DIR / FINAL_PANEL_FILENAME)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(dst_path, index=False)
    write_cleaning_report(audit)
    return cleaned_df, audit
