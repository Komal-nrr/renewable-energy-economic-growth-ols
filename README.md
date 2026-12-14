# Empirical Assessment of Renewable Energy, Economic Development & Environmental Sustainability

An end-to-end, reproducible econometric research platform and interactive Streamlit analytics dashboard examining how renewable energy adoption relates to economic growth, GDP per capita, and $\text{CO}_2$ emissions across **217 economies (2000–2024)** using official World Bank Open Data.

**Live Interactive Dashboard:** [https://renewable-energy-economic-growth-ols.streamlit.app/](https://renewable-energy-economic-growth-ols.streamlit.app/)

---

## Research Questions

- **Primary Question:** How does renewable energy consumption relate to economic growth, GDP per capita, and $\text{CO}_2$ emissions across countries?
- Do countries with greater renewable energy adoption exhibit different economic growth patterns?
- Is renewable energy consumption associated with lower $\text{CO}_2$ emissions per capita?
- How do fossil fuel dependence and energy intensity affect these relationships?
- Do relationships differ between Developed (High-income) and Developing economies?
- How do pooled OLS associations compare to two-way Country and Year Fixed Effects panel estimates?

> **Methodological Scope:** Observational OLS and fixed-effects panel models identify conditional statistical associations rather than independent causal effects.

---

## Key Empirical Findings (2000–2024 Panel)

- **Economic Levels (Models A, B, E1):** Unadjusted and pooled OLS models show a negative association between renewable energy share and GDP per capita (Model B: $\beta = -0.01731$, $p < 0.001$), reflecting heavy traditional biomass reliance in developing economies (mean renewable share 40.83% vs 12.41% in developed economies). However, within Developed economies ($\beta = -0.00178$, $p = 0.312$) and under **Two-Way Country + Year Fixed Effects** (Model E1: $\beta = -0.00715$, $p = 0.0560$), this negative level association disappears at the 5% threshold.
- **Economic Growth (Model C):** Renewable energy share has a modest positive conditional association with annual GDP growth ($\beta = +0.02094$, $p = 0.0041$, $R^2 = 0.0861$).
- **$\text{CO}_2$ Emissions (Models D, E2):** Across both pooled OLS (Model D: $\beta = -0.01002$, $p < 0.001$) and **Two-Way Fixed Effects** (Model E2: $\beta = -0.00901$, $p = 0.0083$, within $R^2 = 0.7170$), higher renewable energy share is consistently associated with lower per-capita $\text{CO}_2$ emissions ($\approx -0.90\%$ per 1 percentage point increase).

Full findings and diagnostics are documented in [outputs/reports/research_report.md](outputs/reports/research_report.md) and [outputs/reports/research_report.pdf](outputs/reports/research_report.pdf).

---

## Architecture

```text
.
├── app/
│   ├── main.py                         # Streamlit entrypoint (st.navigation)
│   ├── pages/
│   │   ├── overview.py                 # Page 1: Global Overview & KPIs
│   │   ├── country_analysis.py         # Page 2: Country Explorer & Benchmarking
│   │   ├── economic_analysis.py        # Page 3: Economic Analysis & OLS Fit
│   │   ├── environmental_analysis.py   # Page 4: Environmental & Energy Mix Analysis
│   │   ├── regression_analysis.py      # Page 5: Predefined Models A-E & Dynamic Builder
│   │   └── data_explorer.py            # Page 6: Filterable Data Table & CSV Exports
│   ├── components/ui.py                # Styling, KPI cards, and error guards
│   └── utils/data_loader.py            # Cached dataset & table loaders
├── src/
│   ├── config.py                       # 14 WDI indicator specs & workspace paths
│   ├── data/
│   │   ├── fetcher.py                  # Paginated WDI v2 API client with retries
│   │   ├── validator.py                # Schema, duplicate, and bounds validation
│   │   ├── merger.py                   # Multi-indicator & custom CSV panel merger
│   │   └── cleaner.py                  # Cleaning, missingness audit, feature engineering
│   ├── analysis/
│   │   ├── eda.py                      # Summary stats & EDA chart exports
│   │   ├── correlation.py              # Pearson & Spearman correlation matrices
│   │   ├── regression.py               # Models A-D (OLS HC3) & Model E (PanelOLS FE)
│   │   ├── diagnostics.py              # VIF, BP, JB, DW, Ramsey RESET, Cook's D
│   │   ├── interpretation.py           # Associational reporting helpers
│   │   └── report_pdf.py               # PDF report builder
│   └── visualization/charts.py         # Interactive Plotly visualizations
├── data/
│   ├── raw/                            # Per-indicator raw CSVs & API metadata
│   ├── interim/                        # Regenerable merged panel (excluded from Git; see below)
│   └── processed/                      # final_panel_dataset.csv (5,425 rows, 41 cols)
├── notebooks/
│   └── 01_eda_exploratory_analysis.ipynb
├── outputs/
│   ├── figures/                        # EDA & diagnostic plots
│   ├── models/                         # Saved regression summaries
│   ├── reports/                        # Research report (Markdown & PDF)
│   └── tables/                         # Summary, correlation, VIF & model tables
├── docs/                               # Collection & cleaning audit reports
├── tests/                              # Pytest suite (data, econometrics, dashboard)
├── run_pipeline.py                     # End-to-end CLI pipeline
├── PROJECT_STATUS.md
└── requirements.txt
```

---

## Dataset Sources & Indicator Dictionary

**Primary Source:** World Bank Open Data — World Development Indicators (WDI API v2, `https://api.worldbank.org/v2`), 2000–2024 across 217 economies (excluding World Bank regional aggregates).

| Column | WDI Code | Description | Unit | Coverage |
|---|---|---|---|---:|
| `renewable_energy_pct` | `EG.FEC.RNEW.ZS` | Renewable energy consumption | % of total final energy | 86.67% |
| `renewable_electricity_pct` | `EG.ELC.RNEW.ZS` | Renewable electricity output | % of total electricity | 81.94% |
| `fossil_fuel_pct` | `EG.USE.COMM.FO.ZS` | Fossil fuel energy consumption | % of total energy | 70.69% |
| `gdp_pc_const` | `NY.GDP.PCAP.KD` | GDP per capita | Constant 2015 US$ | 95.10% |
| `gdp_growth_pct` | `NY.GDP.MKTP.KD.ZG` | GDP growth | Annual % | 95.26% |
| `industry_gdp_pct` | `NV.IND.TOTL.ZS` | Industry value added | % of GDP | 90.16% |
| `trade_openness_pct` | `NE.TRD.GNFS.ZS` | Trade | % of GDP | 82.03% |
| `fdi_gdp_pct` | `BX.KLT.DINV.WD.GD.ZS` | Foreign direct investment, net inflows | % of GDP | 89.27% |
| `gross_cap_form_pct` | `NE.GDI.TOTL.ZS` | Gross capital formation | % of GDP | 78.76% |
| `inflation_pct` | `FP.CPI.TOTL.ZG` | Inflation, consumer prices | Annual % | 83.47% |
| `co2_pc_tons` | `EN.GHG.CO2.PC.CE.AR5`* | $\text{CO}_2$ emissions per capita | Metric tons per capita | 93.55% |
| `energy_use_pc_kgoe` | `EG.USE.PCAP.KG.OE` | Energy use per capita | kg oil equiv. per capita | 70.69% |
| `population` | `SP.POP.TOTL` | Total population | Persons | 100.00% |
| `urban_pop_pct` | `SP.URB.TOTL.IN.ZS` | Urban population | % of total population | 100.00% |

*\*Note: Legacy code `EN.ATM.CO2E.PC` returned 0 observations from the live World Bank API; the pipeline automatically retrieved its official replacement `EN.GHG.CO2.PC.CE.AR5`.* See [docs/data_collection_report.md](docs/data_collection_report.md) for full details.

---

## Installation & Reproducible Setup

```bash
git clone https://github.com/Komal-nrr/renewable-energy-economic-growth-ols.git
cd renewable-energy-economic-growth-ols

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Running the Pipeline & Dashboard

1. **Run the full end-to-end data collection, cleaning, EDA, and econometric pipeline:**
   ```bash
   python run_pipeline.py
   ```
   This fetches the World Bank WDI indicators into `data/raw/`, builds the intermediate merged panel `data/interim/merged_panel.csv` (excluded from Git as a regenerable build artifact), and produces `data/processed/final_panel_dataset.csv`, EDA figures/tables, and Models A–E.

   To regenerate `data/interim/merged_panel.csv` offline from the tracked `data/raw/` CSVs and re-run cleaning, EDA, and models without hitting the API:
   ```bash
   python -c "from src.data.merger import merge_raw_indicators; merge_raw_indicators()"
   python run_pipeline.py --skip-fetch
   ```
   *(If `data/interim/merged_panel.csv` already exists locally, `python run_pipeline.py --skip-fetch` can be run directly.)*

2. **Launch the interactive Streamlit dashboard:**
   Open the hosted dashboard at [https://renewable-energy-economic-growth-ols.streamlit.app/](https://renewable-energy-economic-growth-ols.streamlit.app/), or run locally:
   ```bash
   streamlit run app/main.py
   ```

3. **Run the automated QA test suite:**
   ```bash
   pytest -v
   ```

---

## Visual Outputs

Generated static plots are saved in `outputs/figures/`:
- **Developed vs Developing Trends:** [outputs/figures/eda_developed_vs_developing_trends.png](outputs/figures/eda_developed_vs_developing_trends.png)
- **Renewable Energy vs Log $\text{CO}_2$:** [outputs/figures/eda_renewable_vs_lnco2.png](outputs/figures/eda_renewable_vs_lnco2.png)
- **Model B Diagnostics (Residuals, Q-Q, Cook's D):** [outputs/figures/model_b_diagnostics.png](outputs/figures/model_b_diagnostics.png)
- **Model D Diagnostics (Residuals, Q-Q, Cook's D):** [outputs/figures/model_d_diagnostics.png](outputs/figures/model_d_diagnostics.png)

---

## Research Limitations

- Observational regression (including two-way Fixed Effects) cannot eliminate reverse causality or time-varying omitted policy shocks.
- World Bank `EG.FEC.RNEW.ZS` bundles modern renewables with traditional biomass, creating compositional differences between Developed and Developing economies.
- Complete-case estimation preserves real variation without synthetic interpolation, reducing panel sample size from 5,425 to ~2,911–3,182 observations in multi-control specifications where `fossil_fuel_pct` and `energy_use_pc_kgoe` have 70.69% coverage.
