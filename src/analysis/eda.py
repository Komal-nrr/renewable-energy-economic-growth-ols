"""Comprehensive Exploratory Data Analysis (EDA) and chart exports."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import FIGURES_DIR, TABLES_DIR

CORE_EDA_COLS: tuple[str, ...] = (
    "gdp_pc_const",
    "ln_gdp_pc_const",
    "gdp_growth_pct",
    "renewable_energy_pct",
    "renewable_electricity_pct",
    "fossil_fuel_pct",
    "co2_pc_tons",
    "ln_co2_pc_tons",
    "energy_use_pc_kgoe",
    "gross_cap_form_pct",
    "industry_gdp_pct",
    "trade_openness_pct",
    "fdi_gdp_pct",
    "inflation_pct",
    "urban_pop_pct",
)


def compute_summary_statistics(
    df: pd.DataFrame,
    columns: Sequence[str] = CORE_EDA_COLS,
    tables_dir: Path = TABLES_DIR,
) -> pd.DataFrame:
    """Compute N, mean, median, std, min, quartiles, max, skewness, and kurtosis."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    cols = [c for c in columns if c in df.columns]
    stats = df[cols].describe(percentiles=[0.25, 0.5, 0.75]).T
    stats = stats.rename(columns={"50%": "median", "25%": "q25", "75%": "q75"})
    stats["skewness"] = df[cols].skew()
    stats["kurtosis"] = df[cols].kurtosis()
    stats["missing_pct"] = (df[cols].isna().mean() * 100).round(2)
    stats.to_csv(tables_dir / "summary_statistics.csv")
    return stats


def compute_economy_group_comparison(
    df: pd.DataFrame,
    columns: Sequence[str] = (
        "gdp_pc_const",
        "gdp_growth_pct",
        "renewable_energy_pct",
        "renewable_electricity_pct",
        "fossil_fuel_pct",
        "co2_pc_tons",
        "energy_use_pc_kgoe",
    ),
    tables_dir: Path = TABLES_DIR,
) -> pd.DataFrame:
    """Compare mean and median indicators across Developed vs Developing economies."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    if "economy_group" not in df.columns:
        return pd.DataFrame()
    cols = [c for c in columns if c in df.columns]
    grouped = df.groupby("economy_group")[cols].agg(["count", "mean", "median", "std"])
    grouped.to_csv(tables_dir / "developed_vs_developing_summary.csv")
    return grouped


def generate_eda_figures(
    df: pd.DataFrame,
    figures_dir: Path = FIGURES_DIR,
) -> list[Path]:
    """Generate publication-quality Matplotlib/Seaborn EDA figures."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    saved: list[Path] = []

    # 1. Missing-value heatmap (indicator coverage by year)
    indicator_cols = [c for c in CORE_EDA_COLS if c in df.columns and not c.startswith("ln_")]
    if "year" in df.columns and indicator_cols:
        cov_by_year = df.groupby("year")[indicator_cols].apply(lambda g: g.isna().mean() * 100)
        fig, ax = plt.subplots(figsize=(12, 6))
        sns.heatmap(
            cov_by_year.T,
            cmap="YlOrRd",
            vmin=0,
            vmax=100,
            cbar_kws={"label": "Missing Observations (%)"},
            ax=ax,
        )
        ax.set_title("Missingness Heatmap Across Indicators and Years (%)")
        ax.set_xlabel("Year")
        ax.set_ylabel("Indicator")
        fig.tight_layout()
        p = figures_dir / "eda_missingness_heatmap.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        saved.append(p)

    # 2. Distribution plots for key variables
    dist_cols = [
        ("renewable_energy_pct", "Renewable Energy Consumption (% of final energy)"),
        ("ln_gdp_pc_const", "Log GDP per Capita (constant 2015 US$)"),
        ("gdp_growth_pct", "GDP Growth (annual %)"),
        ("ln_co2_pc_tons", "Log CO2 Emissions (metric tons per capita)"),
    ]
    available_dist = [(c, lbl) for c, lbl in dist_cols if c in df.columns]
    if available_dist:
        fig, axes = plt.subplots(2, 2, figsize=(12, 8))
        for ax, (col, title) in zip(axes.flat, available_dist):
            vals = df[col].dropna()
            if col == "gdp_growth_pct" and len(vals) > 20:
                q_low, q_high = vals.quantile([0.01, 0.99])
                vals = vals[(vals >= q_low) & (vals <= q_high)]
            sns.histplot(vals, kde=True, bins=35, color="#1f7a5c", ax=ax)
            ax.set_title(title)
            ax.set_xlabel(col)
        fig.suptitle("Indicator Distributions (Global Panel)", fontsize=14, y=1.01)
        fig.tight_layout()
        p = figures_dir / "eda_distributions.png"
        fig.savefig(p, dpi=200, bbox_inches="tight")
        plt.close(fig)
        saved.append(p)

    # 3. Renewable energy vs Log GDP per capita (by economy group)
    if {"renewable_energy_pct", "ln_gdp_pc_const"}.issubset(df.columns):
        plot_df = df.dropna(subset=["renewable_energy_pct", "ln_gdp_pc_const"])
        fig, ax = plt.subplots(figsize=(9, 6))
        hue_col = "economy_group" if "economy_group" in plot_df.columns else None
        sns.scatterplot(
            data=plot_df,
            x="renewable_energy_pct",
            y="ln_gdp_pc_const",
            hue=hue_col,
            alpha=0.4,
            s=22,
            ax=ax,
        )
        sns.regplot(
            data=plot_df,
            x="renewable_energy_pct",
            y="ln_gdp_pc_const",
            scatter=False,
            color="#111827",
            line_kws={"linewidth": 2, "label": "Pooled Linear Fit"},
            ax=ax,
        )
        ax.set_title("Renewable Energy Consumption vs Log GDP per Capita")
        ax.set_xlabel("Renewable Energy Consumption (% of total final energy)")
        ax.set_ylabel("Log GDP per Capita (constant 2015 US$)")
        fig.tight_layout()
        p = figures_dir / "eda_renewable_vs_lngdp.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        saved.append(p)

    # 4. Renewable energy vs Log CO2 per capita
    if {"renewable_energy_pct", "ln_co2_pc_tons"}.issubset(df.columns):
        plot_df = df.dropna(subset=["renewable_energy_pct", "ln_co2_pc_tons"])
        fig, ax = plt.subplots(figsize=(9, 6))
        hue_col = "economy_group" if "economy_group" in plot_df.columns else None
        sns.scatterplot(
            data=plot_df,
            x="renewable_energy_pct",
            y="ln_co2_pc_tons",
            hue=hue_col,
            alpha=0.4,
            s=22,
            ax=ax,
        )
        sns.regplot(
            data=plot_df,
            x="renewable_energy_pct",
            y="ln_co2_pc_tons",
            scatter=False,
            color="#111827",
            line_kws={"linewidth": 2},
            ax=ax,
        )
        ax.set_title("Renewable Energy Consumption vs Log CO2 Emissions per Capita")
        ax.set_xlabel("Renewable Energy Consumption (% of total final energy)")
        ax.set_ylabel("Log CO2 Emissions (metric tons per capita)")
        fig.tight_layout()
        p = figures_dir / "eda_renewable_vs_lnco2.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        saved.append(p)

    # 5. Global & Economy-Group Time-Series Trends
    if {"year", "renewable_energy_pct", "co2_pc_tons", "economy_group"}.issubset(df.columns):
        yearly = (
            df.groupby(["year", "economy_group"], as_index=False)[
                ["renewable_energy_pct", "co2_pc_tons", "gdp_pc_const"]
            ]
            .mean(numeric_only=True)
        )
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
        sns.lineplot(data=yearly, x="year", y="renewable_energy_pct", hue="economy_group", marker="o", ax=axes[0])
        axes[0].set_title("Mean Renewable Energy Share (%)")
        axes[0].set_ylabel("% of Final Energy")

        sns.lineplot(data=yearly, x="year", y="gdp_pc_const", hue="economy_group", marker="o", ax=axes[1])
        axes[1].set_title("Mean GDP per Capita (2015 US$)")
        axes[1].set_ylabel("Constant 2015 US$")

        sns.lineplot(data=yearly, x="year", y="co2_pc_tons", hue="economy_group", marker="o", ax=axes[2])
        axes[2].set_title("Mean CO2 Emissions per Capita")
        axes[2].set_ylabel("Metric Tons per Capita")

        fig.suptitle("Developed vs Developing Economy Trends Over Time", fontsize=13, y=1.03)
        fig.tight_layout()
        p = figures_dir / "eda_developed_vs_developing_trends.png"
        fig.savefig(p, dpi=200, bbox_inches="tight")
        plt.close(fig)
        saved.append(p)

    # 6. Selected Major Countries Time-Series Comparison
    sample_iso3 = ["USA", "DEU", "CHN", "IND", "BRA", "NOR"]
    sub = df[df["iso3"].isin(sample_iso3)].dropna(subset=["renewable_energy_pct"])
    if not sub.empty:
        fig, axes = plt.subplots(1, 2, figsize=(13, 5))
        sns.lineplot(data=sub, x="year", y="renewable_energy_pct", hue="country_name", ax=axes[0])
        axes[0].set_title("Renewable Energy Trajectory (Selected Economies)")
        axes[0].set_ylabel("% of Final Energy")

        sub_co2 = df[df["iso3"].isin(sample_iso3)].dropna(subset=["co2_pc_tons"])
        if not sub_co2.empty:
            sns.lineplot(data=sub_co2, x="year", y="co2_pc_tons", hue="country_name", ax=axes[1])
            axes[1].set_title("CO2 Emissions per Capita (Selected Economies)")
            axes[1].set_ylabel("Metric Tons per Capita")

        fig.tight_layout()
        p = figures_dir / "eda_country_comparison.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        saved.append(p)

    return saved
