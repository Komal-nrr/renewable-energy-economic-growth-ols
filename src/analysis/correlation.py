"""Pearson and Spearman correlation analysis and heatmaps."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.config import FIGURES_DIR, TABLES_DIR

CORRELATION_COLS: tuple[str, ...] = (
    "ln_gdp_pc_const",
    "gdp_growth_pct",
    "renewable_energy_pct",
    "renewable_electricity_pct",
    "fossil_fuel_pct",
    "ln_co2_pc_tons",
    "ln_energy_use_pc_kgoe",
    "gross_cap_form_pct",
    "industry_gdp_pct",
    "trade_openness_pct",
    "fdi_gdp_pct",
    "inflation_pct",
    "urban_pop_pct",
)


def compute_correlations(
    df: pd.DataFrame,
    columns: Sequence[str] = CORRELATION_COLS,
    tables_dir: Path = TABLES_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute Pearson and Spearman correlation matrices and export heatmaps."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    cols = [c for c in columns if c in df.columns]
    pearson = df[cols].corr(method="pearson")
    spearman = df[cols].corr(method="spearman")

    pearson.to_csv(tables_dir / "correlation_pearson.csv")
    spearman.to_csv(tables_dir / "correlation_spearman.csv")

    fig, axes = plt.subplots(1, 2, figsize=(18, 7.5))
    sns.heatmap(pearson, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True, ax=axes[0])
    axes[0].set_title("Pearson Correlation Matrix (Linear Association)")

    sns.heatmap(spearman, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True, ax=axes[1])
    axes[1].set_title("Spearman Correlation Matrix (Monotonic Rank Association)")

    fig.tight_layout()
    fig.savefig(figures_dir / "eda_correlation_matrices.png", dpi=200)
    plt.close(fig)

    return pearson, spearman
