"""Reusable Plotly interactive visualizations for the Streamlit dashboard."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import statsmodels.api as sm

from src.config import INDICATOR_BY_COLUMN

PALETTE = {
    "primary": "#15803d",
    "secondary": "#0f766e",
    "accent": "#ca8a04",
    "danger": "#b91c1c",
    "charcoal": "#1f2937",
    "Developed": "#0f766e",
    "Developing": "#15803d",
}


def indicator_label(col: str) -> str:
    """Return human-readable label with units if defined in config."""
    spec = INDICATOR_BY_COLUMN.get(col)
    if spec:
        return f"{spec.label} ({spec.unit})"
    custom_labels = {
        "ln_gdp_pc_const": "Log GDP per Capita (ln constant 2015 US$)",
        "ln_co2_pc_tons": "Log CO2 Emissions per Capita (ln t/capita)",
        "ln_energy_use_pc_kgoe": "Log Energy Use per Capita (ln kgoe/capita)",
        "ln_population": "Log Population",
        "renewable_minus_fossil_pp": "Renewable Minus Fossil Share (percentage points)",
        "gdp_pc_growth_calc": "Calculated GDP per Capita Growth (%)",
    }
    return custom_labels.get(col, col)


def plot_global_trends(df: pd.DataFrame, metrics: list[str]) -> go.Figure:
    """Line chart of yearly global averages across selected metrics."""
    yearly = df.groupby("year", as_index=False)[metrics].mean(numeric_only=True)
    melted = yearly.melt(id_vars="year", var_name="indicator", value_name="mean_value")
    melted["indicator_label"] = melted["indicator"].map(indicator_label)
    fig = px.line(
        melted,
        x="year",
        y="mean_value",
        color="indicator_label",
        markers=True,
        facet_row="indicator_label",
        height=240 * max(1, len(metrics)),
        title="Global Annual Averages Over Time",
    )
    fig.update_yaxes(matches=None)
    fig.update_layout(showlegend=False, margin=dict(t=60, l=40, r=20, b=40))
    return fig


def plot_country_vs_global(
    df: pd.DataFrame,
    country_iso3: str,
    metric: str,
) -> go.Figure:
    """Plot a country's historical trajectory against the global annual mean."""
    country_df = df[df["iso3"] == country_iso3].sort_values("year")
    country_name = country_df["country_name"].iloc[0] if not country_df.empty else country_iso3
    global_mean = df.groupby("year", as_index=False)[metric].mean(numeric_only=True)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=country_df["year"],
            y=country_df[metric],
            mode="lines+markers",
            name=country_name,
            line=dict(color=PALETTE["primary"], width=3),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=global_mean["year"],
            y=global_mean[metric],
            mode="lines",
            name="Global Mean",
            line=dict(color=PALETTE["charcoal"], width=2, dash="dash"),
        )
    )
    fig.update_layout(
        title=f"{country_name} vs Global Mean — {indicator_label(metric)}",
        xaxis_title="Year",
        yaxis_title=indicator_label(metric),
        hovermode="x unified",
        height=380,
    )
    return fig


def plot_scatter_with_ols_ci(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str | None = "economy_group",
    title: str | None = None,
) -> go.Figure:
    """Scatterplot with OLS linear fit and 95% confidence band."""
    sub = df.dropna(subset=[x_col, y_col]).copy()
    hover_cols = [c for c in ("country_name", "iso3", "year") if c in sub.columns]

    fig = px.scatter(
        sub,
        x=x_col,
        y=y_col,
        color=color_col if color_col and color_col in sub.columns else None,
        color_discrete_map=PALETTE,
        opacity=0.55,
        hover_data=hover_cols,
        title=title or f"{indicator_label(y_col)} vs {indicator_label(x_col)}",
        height=460,
    )

    if len(sub) >= 10:
        X = sm.add_constant(sub[x_col].to_numpy(dtype=float))
        y = sub[y_col].to_numpy(dtype=float)
        fit = sm.OLS(y, X).fit()
        x_grid = np.linspace(float(sub[x_col].min()), float(sub[x_col].max()), 120)
        pred = fit.get_prediction(sm.add_constant(x_grid)).summary_frame(alpha=0.05)

        fig.add_trace(
            go.Scatter(
                x=x_grid,
                y=pred["mean"],
                mode="lines",
                name="OLS Fit",
                line=dict(color="#111827", width=2.5),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=np.concatenate([x_grid, x_grid[::-1]]),
                y=np.concatenate([pred["mean_ci_upper"], pred["mean_ci_lower"][::-1]]),
                fill="toself",
                fillcolor="rgba(17, 24, 39, 0.12)",
                line=dict(color="rgba(255,255,255,0)"),
                hoverinfo="skip",
                name="95% CI",
            )
        )

    fig.update_layout(
        xaxis_title=indicator_label(x_col),
        yaxis_title=indicator_label(y_col),
    )
    return fig


def plot_residuals_vs_fitted(fitted: np.ndarray, residuals: np.ndarray, title: str = "Residuals vs Fitted") -> go.Figure:
    """Interactive Residuals vs Fitted diagnostic chart."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=fitted,
            y=residuals,
            mode="markers",
            marker=dict(color=PALETTE["primary"], opacity=0.45, size=6),
            name="Residuals",
        )
    )
    fig.add_hline(y=0, line_dash="dash", line_color=PALETTE["danger"])
    fig.update_layout(
        title=title,
        xaxis_title="Fitted Values",
        yaxis_title="Residuals",
        height=380,
    )
    return fig
