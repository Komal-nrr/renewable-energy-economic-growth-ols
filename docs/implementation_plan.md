# Implementation Plan

## 1. Repository Audit Summary

### Existing Assets
- `src/config.py`: Contained 6 World Bank WDI indicators (`NY.GDP.PCAP.KD`, `NY.GDP.MKTP.KD.ZG`, `EG.FEC.RNEW.ZS`, `NE.GDI.FTOT.ZS`, `SL.TLF.TOTL.IN`, `NE.TRD.GNFS.ZS`).
- `src/fetch_data.py`: Implemented paginated World Bank v2 JSON requests, aggregate region exclusion (`region.id != "NA"`), and OWID CSV download.
- `src/clean_data.py`: Implemented numeric coercion, positive-value log transforms, and panel log GDP growth.
- `src/eda.py` & `src/ols_model.py`: Implemented summary statistics, correlation matrix, OLS with HC3/clustered standard errors, VIF, Breusch-Pagan, White, Jarque-Bera, Ramsey RESET, Durbin-Watson, and residual/Q-Q plots.
- `tests/test_pipeline.py`: 2 passing unit tests on synthetic data.

### Gaps Identified
1. Missing 9 requested indicators (renewable electricity %, fossil fuel %, industry value added %, FDI %, gross capital formation `NE.GDI.TOTL.ZS`, inflation %, CO2 per capita, energy use per capita, population, urban population %).
2. No per-indicator raw persistence, retry logic, response schema validation, or interim merged dataset.
3. No dedicated missing-data strategy comparison, outlier flagging, coverage report, or income-group classification (`Developed` / `High income` vs `Developing`).
4. Missing Models A–E (specifically panel Fixed Effects via `linearmodels.PanelOLS`) and Cook's distance influence diagnostics.
5. No Streamlit multipage interactive dashboard (`app/`), no EDA Jupyter notebook, and no research report.

## 2. Target Architecture

- `src/config.py`: Centralized indicator dictionary, model definitions, and directory paths.
- `src/data/`: `fetcher.py`, `validator.py`, `merger.py`, `cleaner.py` (preserving backward-compatible logic from the initial modules and removing superseded duplicates once migrated).
- `src/analysis/`: `eda.py`, `correlation.py`, `regression.py`, `diagnostics.py`, `interpretation.py`.
- `src/visualization/`: `charts.py` (Plotly figures shared by dashboard and reporting) and static Matplotlib diagnostic exports.
- `app/`: `main.py` and 6 pages (`overview.py`, `country_analysis.py`, `economic_analysis.py`, `environmental_analysis.py`, `regression_analysis.py`, `data_explorer.py`) plus `utils/` and `components/`.
- `run_pipeline.py`: Reproducible CLI orchestrating collection, cleaning, EDA, modeling, diagnostics, and report data generation.
- `tests/`: Automated pytest suite covering data validation, statistical correctness, and Streamlit app behavior.
