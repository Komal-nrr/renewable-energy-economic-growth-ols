"""Merge raw WDI indicator CSVs and optional uploaded CSV datasets into an interim panel."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import (
    COUNTRY_META_FILENAME,
    DATA_INTERIM_DIR,
    DATA_RAW_DIR,
    DATA_RAW_INDICATORS_DIR,
    INDICATOR_SPECS,
    MERGED_INTERIM_FILENAME,
)


def merge_raw_indicators(
    raw_indicators_dir: Path = DATA_RAW_INDICATORS_DIR,
    country_meta_path: Path | None = None,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """Outer-merge all per-indicator raw CSVs on (iso3, year) and attach country metadata."""
    meta_path = country_meta_path or (DATA_RAW_DIR / COUNTRY_META_FILENAME)
    merged: pd.DataFrame | None = None

    for spec in INDICATOR_SPECS:
        file_path = raw_indicators_dir / f"{spec.column}.csv"
        if not file_path.exists():
            continue
        df = pd.read_csv(file_path)
        if df.empty or spec.column not in df.columns:
            continue

        df = df[["iso3", "country_name", "year", spec.column]].drop_duplicates(
            subset=["iso3", "year"]
        )
        if merged is None:
            merged = df
        else:
            merged = merged.merge(
                df[["iso3", "year", spec.column]],
                on=["iso3", "year"],
                how="outer",
            )

    if merged is None:
        raise FileNotFoundError(
            f"No raw indicator files found in {raw_indicators_dir}. Run data collection first."
        )

    if meta_path.exists():
        meta_df = pd.read_csv(meta_path)
        merged = merged.drop(columns=["country_name"], errors="ignore").merge(
            meta_df[["iso3", "country_name", "region", "income_level", "economy_group"]],
            on="iso3",
            how="left",
        )

    ordered_prefix = [
        c
        for c in ("iso3", "country_name", "region", "income_level", "economy_group", "year")
        if c in merged.columns
    ]
    other_cols = [c for c in merged.columns if c not in ordered_prefix]
    merged = merged[ordered_prefix + other_cols].sort_values(["iso3", "year"]).reset_index(drop=True)

    target = output_path or (DATA_INTERIM_DIR / MERGED_INTERIM_FILENAME)
    target.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(target, index=False)
    return merged


def merge_custom_csv(
    base_df: pd.DataFrame,
    uploaded_df: pd.DataFrame,
    iso_col: str = "iso3",
    year_col: str = "year",
) -> pd.DataFrame:
    """Merge a user-uploaded CSV dataset onto the panel using ISO3 code and Year."""
    custom = uploaded_df.copy()
    if iso_col not in custom.columns or year_col not in custom.columns:
        raise ValueError(f"Uploaded CSV must include '{iso_col}' and '{year_col}' columns.")

    custom = custom.rename(columns={iso_col: "iso3", year_col: "year"})
    custom["iso3"] = custom["iso3"].astype(str).str.strip().str.upper()
    custom["year"] = pd.to_numeric(custom["year"], errors="coerce").astype("Int64")
    custom = custom.dropna(subset=["iso3", "year"]).drop_duplicates(subset=["iso3", "year"])

    new_cols = [c for c in custom.columns if c not in base_df.columns or c in ("iso3", "year")]
    return base_df.merge(custom[new_cols], on=["iso3", "year"], how="left")
