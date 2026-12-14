"""Data schema, API payload, and value-range validation utilities."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.config import INDICATOR_BY_COLUMN


def validate_wdi_payload(payload: Any, context: str = "WDI API") -> tuple[dict, list[dict]]:
    """Validate that a World Bank v2 JSON response has expected [meta, data] shape."""
    if not isinstance(payload, list) or len(payload) == 0:
        raise ValueError(f"{context}: expected non-empty JSON list, got {type(payload).__name__}.")

    if isinstance(payload[0], dict) and "message" in payload[0]:
        raise ValueError(f"{context}: API error payload received: {payload[0]['message']}")

    if len(payload) < 2 or not isinstance(payload[0], dict):
        raise ValueError(f"{context}: malformed pagination metadata in API response.")

    data = payload[1]
    if data is None:
        return payload[0], []
    if not isinstance(data, list):
        raise ValueError(f"{context}: expected list of observations, got {type(data).__name__}.")

    return payload[0], data


def validate_panel_integrity(df: pd.DataFrame) -> dict[str, Any]:
    """Run structural, type, duplicate, and bounds checks on a panel DataFrame."""
    issues: list[str] = []

    required_id_cols = {"iso3", "country_name", "year"}
    missing_ids = required_id_cols - set(df.columns)
    if missing_ids:
        issues.append(f"Missing identifier columns: {sorted(missing_ids)}")

    duplicate_count = 0
    if {"iso3", "year"}.issubset(df.columns):
        duplicate_count = int(df.duplicated(subset=["iso3", "year"]).sum())
        if duplicate_count > 0:
            issues.append(f"Found {duplicate_count} duplicate (iso3, year) rows.")

    year_min = int(df["year"].min()) if "year" in df.columns and df["year"].notna().any() else None
    year_max = int(df["year"].max()) if "year" in df.columns and df["year"].notna().any() else None

    out_of_range_pct: dict[str, int] = {}
    for col, spec in INDICATOR_BY_COLUMN.items():
        if spec.is_percentage and col in df.columns:
            series = pd.to_numeric(df[col], errors="coerce")
            bad = int(((series < 0) | (series > 100)).sum())
            if bad > 0:
                out_of_range_pct[col] = bad
                issues.append(f"{col} has {bad} values outside [0, 100].")

    non_positive_strict: dict[str, int] = {}
    for col in ("gdp_pc_const", "population", "co2_pc_tons", "energy_use_pc_kgoe"):
        if col in df.columns:
            series = pd.to_numeric(df[col], errors="coerce")
            bad = int((series <= 0).sum()) if col in ("gdp_pc_const", "population") else int((series < 0).sum())
            if bad > 0:
                non_positive_strict[col] = bad
                issues.append(f"{col} has {bad} invalid non-positive/negative values.")

    return {
        "row_count": int(len(df)),
        "country_count": int(df["iso3"].nunique()) if "iso3" in df.columns else 0,
        "year_min": year_min,
        "year_max": year_max,
        "duplicate_country_year": duplicate_count,
        "out_of_range_percentages": out_of_range_pct,
        "invalid_non_positive": non_positive_strict,
        "issues": issues,
        "is_valid": len(issues) == 0,
    }
