"""Generate a clean PDF version of the Research Report with embedded figures."""

from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF

from src.config import FIGURES_DIR, REPORTS_DIR


def _sanitize_text(text: str) -> str:
    """Replace Unicode symbols unsupported by standard Helvetica PDF fonts."""
    replacements = {
        "—": "-",
        "–": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "₂": "2",
        "²": "^2",
        "×": "x",
        "≥": ">=",
        "≤": "<=",
        "≈": "~=",
        "\\text{CO}_2": "CO2",
        "\\beta": "beta",
        "\\varepsilon": "eps",
        "\\alpha": "alpha",
        "\\gamma": "gamma",
        "\\ln": "ln",
        "\\approx": "~=",
    }
    out = text
    for k, v in replacements.items():
        out = out.replace(k, v)
    out = re.sub(r"\$([^$]+)\$", r"\1", out)
    out = out.replace("**", "").replace("`", "")
    return out.encode("latin-1", errors="replace").decode("latin-1")


def build_research_report_pdf(
    md_path: Path | None = None,
    pdf_path: Path | None = None,
    figures_dir: Path = FIGURES_DIR,
) -> Path:
    """Render outputs/reports/research_report.md into a formatted PDF report."""
    src_md = md_path or (REPORTS_DIR / "research_report.md")
    dst_pdf = pdf_path or (REPORTS_DIR / "research_report.pdf")
    dst_pdf.parent.mkdir(parents=True, exist_ok=True)

    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    width = pdf.epw

    lines = src_md.read_text(encoding="utf-8").splitlines()
    for line in lines:
        clean = _sanitize_text(line.strip())
        if not clean or clean == "---":
            pdf.ln(3)
            continue
        pdf.set_x(pdf.l_margin)
        if clean.startswith("# "):
            pdf.set_font("Helvetica", "B", 16)
            pdf.multi_cell(width, 8, clean[2:])
            pdf.ln(2)
        elif clean.startswith("## "):
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(width, 7, clean[3:])
            pdf.ln(1)
        elif clean.startswith("### "):
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 11)
            pdf.multi_cell(width, 6, clean[4:])
        elif clean.startswith("|"):
            pdf.set_font("Courier", "", 7)
            pdf.multi_cell(width, 4.2, clean)
        else:
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(width, 5.5, clean)

    # Append key analytical figures as an appendix page
    appendix_figs = [
        ("Developed vs Developing Trends Over Time", figures_dir / "eda_developed_vs_developing_trends.png"),
        ("Renewable Energy vs Log CO2 Emissions", figures_dir / "eda_renewable_vs_lnco2.png"),
        ("Model B Residual & Cook's Distance Diagnostics", figures_dir / "model_b_diagnostics.png"),
        ("Model D Residual & Cook's Distance Diagnostics", figures_dir / "model_d_diagnostics.png"),
    ]
    existing = [(title, p) for title, p in appendix_figs if p.exists()]
    if existing:
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 8, "Appendix: Key Empirical Figures", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
        for title, img_path in existing:
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 6, _sanitize_text(title), new_x="LMARGIN", new_y="NEXT")
            pdf.image(str(img_path), w=175)
            pdf.ln(4)

    pdf.output(str(dst_pdf))
    return dst_pdf


if __name__ == "__main__":
    out = build_research_report_pdf()
    print("Generated PDF:", out)
