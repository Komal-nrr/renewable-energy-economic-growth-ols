"""End-to-end reproducible pipeline runner for data collection, cleaning, EDA, and models."""

from __future__ import annotations

import argparse

from src.analysis.correlation import compute_correlations
from src.analysis.eda import (
    compute_economy_group_comparison,
    compute_summary_statistics,
    generate_eda_figures,
)
from src.analysis.regression import run_all_models
from src.data.cleaner import run_cleaning_pipeline
from src.data.fetcher import collect_all_indicators
from src.data.merger import merge_raw_indicators


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run World Bank WDI collection, cleaning, EDA, and Models A-E."
    )
    parser.add_argument(
        "--skip-fetch",
        action="store_true",
        help="Skip downloading from World Bank API and use existing data/raw/indicators/*.csv.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.skip_fetch:
        print("Phase 2: Collecting World Bank WDI indicators...")
        collect_all_indicators()
        merge_raw_indicators()

    print("Phase 3: Cleaning data & engineering features...")
    clean_df, audit = run_cleaning_pipeline()
    print(
        f"Cleaned panel: {audit.cleaned_rows:,} rows across {audit.cleaned_countries} economies "
        f"({audit.year_min}-{audit.year_max}). Validation passed: {audit.validation_result['is_valid']}"
    )

    print("Phase 4: Running EDA & correlation analysis...")
    compute_summary_statistics(clean_df)
    compute_economy_group_comparison(clean_df)
    generate_eda_figures(clean_df)
    compute_correlations(clean_df)

    print("Phases 5-6: Estimating Models A-E and statistical diagnostics...")
    _, comparison_df = run_all_models(clean_df)
    print(comparison_df.to_string(index=False))


if __name__ == "__main__":
    main()
