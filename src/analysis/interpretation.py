"""Evidence-based, non-causal statistical interpretation helpers."""

from __future__ import annotations

import pandas as pd


def format_p_value(p: float) -> str:
    """Format a p-value cleanly for academic reporting."""
    if pd.isna(p):
        return "N/A"
    if p < 0.001:
        return "< 0.001"
    return f"{p:.4f}"


def interpret_coefficient_row(
    dependent: str,
    variable: str,
    coef: float,
    std_err: float,
    p_value: float,
    is_log_y: bool = False,
) -> str:
    """Generate a strict associational interpretation for a single regressor."""
    sig = "statistically significant at the 5% level" if p_value < 0.05 else "not statistically significant at the 5% level"
    direction = "positive" if coef > 0 else ("negative" if coef < 0 else "zero")

    if is_log_y:
        pct_approx = (coef * 100.0)
        magnitude_note = f"a 1-unit increase in `{variable}` is associated with an approximate {pct_approx:+.3f}% change in `{dependent}`"
    else:
        magnitude_note = f"a 1-unit increase in `{variable}` is associated with a {coef:+.4f} unit change in `{dependent}`"

    return (
        f"`{variable}` shows a {direction} partial association ({magnitude_note}; "
        f"SE = {std_err:.4f}, p = {format_p_value(p_value)}), which is {sig}. "
        "This reflects conditional statistical association rather than causal impact."
    )


def summarize_model_comparison(comparison_df: pd.DataFrame) -> list[str]:
    """Produce concise comparative bullet points from the actual model_comparison table."""
    if comparison_df.empty:
        return ["No estimated model results available."]

    notes: list[str] = []
    for _, row in comparison_df.iterrows():
        r2_str = f"R² = {row['r_squared']:.4f}"
        if pd.notna(row.get("r_squared_within")):
            r2_str += f" (within R² = {row['r_squared_within']:.4f})"
        notes.append(
            f"**{row['title']}** ({row['estimator']}, N = {int(row['n_obs']):,}, {int(row['n_countries'])} countries): "
            f"{r2_str}; renewable energy share coef = {row['ren_energy_coef']:+.5f} "
            f"(SE = {row['ren_energy_se']:.5f}, p = {format_p_value(row['ren_energy_p'])})."
        )
    return notes
