# Second-Stage Project Audit Report

**Audit Date:** December 14, 2026  
**Scope:** Independent Econometric, Data Quality, Software Engineering, Dashboard UI, and QA Review

---

## 1. Issues Discovered During Audit

1. **Panel Fixed Effects Diagnostics Mismatch (`src/analysis/regression.py`)**:
   - *Issue:* `fit_panel_fixed_effects` previously computed `DiagnosticBundle` by running `run_ols_diagnostics` on an un-demeaned pooled OLS model (`base_pooled`), which could conflate pooled residual diagnostics with panel FE residuals.
2. **Tautological Variable Selection in Dashboard Regression Builder (`app/pages/regression_analysis.py`)**:
   - *Issue:* `CANDIDATE_INDEPENDENTS` only filtered `c != dep_var`, allowing mathematically redundant pairings such as regressing `ln_gdp_pc_const` on `gdp_pc_const`, `ln_co2_pc_tons` on `co2_pc_tons`, or `ln_energy_use_pc_kgoe` on `energy_use_pc_kgoe`.
3. **Limited Interactive Controls & Diagnostic Visibility on Dashboard**:
   - *Issue:* `app/pages/overview.py` lacked year-window and economy-group filtering; `economic_analysis.py` and `environmental_analysis.py` lacked an interactive 3×IQR outlier-exclusion toggle; and `regression_analysis.py` did not expose Cook's Distance influential points or systematic robustness checks.
4. **Missing Lagged Regressor & Automated Robustness Table**:
   - *Issue:* Neither `cleaner.py` nor `regression.py` computed a 1-year within-country lag (`lag1_renewable_energy_pct`) or exported a structured `robustness_checks.csv` evaluating biomass confounding (`renewable_electricity_pct`), energy-mix collinearity (`fossil_fuel_pct`), log energy intensity (`ln_energy_use_pc_kgoe`), and outlier/coverage sensitivity.
5. **Streamlit Entrypoint Path Resolution (`app/main.py`, `app/pages/*.py`)**:
   - *Issue (resolved prior to stage 2 and re-verified):* Running `streamlit run app/main.py` puts `app/` rather than the project root on `sys.path`, requiring explicit `ROOT_DIR` path insertion.

---

## 2. Corrections & Improvements Made

1. **Panel Residual Diagnostics Fix ([src/analysis/regression.py](../src/analysis/regression.py))**:
   - Updated `fit_panel_fixed_effects` to compute VIF on covariates while evaluating Jarque-Bera and Durbin-Watson directly on the `PanelOLS` fixed-effects residuals (`res.resids`), clearly documenting country-clustered inference.
2. **Tautological Counterpart Exclusion & UI Enhancements ([app/pages/regression_analysis.py](../app/pages/regression_analysis.py))**:
   - Added `EXCLUDED_COUNTERPARTS` mapping to block selecting raw/log transforms of the same variable as both dependent and independent variables.
   - Added a **Robustness & Sensitivity Checks** tab displaying `outputs/tables/robustness_checks.csv` and an expander for **Cook's Distance Influential Country-Years**.
3. **Interactive Dashboard Filters ([app/pages/overview.py](../app/pages/overview.py), [app/pages/economic_analysis.py](../app/pages/economic_analysis.py), [app/pages/environmental_analysis.py](../app/pages/environmental_analysis.py))**:
   - Added Year Window and Economy Group filters to Global Overview and 3×IQR outlier-exclusion toggles to Economic Analysis and Environmental Analysis.
4. **Feature & Robustness Extensions ([src/data/cleaner.py](../src/data/cleaner.py), [src/analysis/regression.py](../src/analysis/regression.py))**:
   - Added `lag1_renewable_energy_pct` (grouped strictly by `iso3` to prevent cross-country bleed) and `run_robustness_checks` exporting 10 sensitivity specifications (`R1a`–`R6`).

---

## 3. Data Quality & Econometric Audit Findings

- **Raw-to-Processed Reconciliation:** Verified **0 numeric mismatches** across all 14 indicators between `data/raw/indicators/*.csv` and `data/processed/final_panel_dataset.csv` (`5,425` rows, `217` sovereign economies/territories, `0` aggregate regions, `0` duplicate country-years).
- **CO₂ Substitution Verification:** Confirmed `EN.ATM.CO2E.PC` returned 0 observations in WDI API v2 and `EN.GHG.CO2.PC.CE.AR5` (`co2_pc_tons`) achieved 93.55% coverage (`5,075` obs across `203` countries). Exactly 50 zero-emission observations (Naoero and Tuvalu) were safely mapped to `NaN` prior to `ln_co2_pc_tons`.
- **Sample-Selection Audit:** Because `EG.FEC.RNEW.ZS` ends in **2022** (`EG.ELC.RNEW.ZS` in **2021**), all regression models estimate on **2000–2022** despite 2023–2024 macroeconomic coverage. Adding `fossil_fuel_pct` and `energy_use_pc_kgoe` (70.69% coverage) drops 50 small-island, microstate, and conflict-affected economies between Model A (209 countries) and Model B (159 countries).
- **Biomass Confounding Resolution:** Replacing `renewable_energy_pct` (`EG.FEC.RNEW.ZS`, which includes traditional biomass) with `renewable_electricity_pct` (`EG.ELC.RNEW.ZS`) in Two-Way Fixed Effects flips the GDP per capita coefficient from `-0.00715` ($p = 0.0560$) to **`+0.00184` ($p = 0.0317$)**, confirming that the pooled negative GDP association is driven by traditional biomass decline during economic development rather than clean-power drag.
- **Country Classification Caveat:** WDI `High income` (`Developed`, $n=86$) includes high-income fossil-fuel exporters (e.g., QAT, KWT, ARE, SAU) alongside OECD economies, which should be noted when interpreting Developed vs Developing averages.

---

## 4. Tests Executed

- Executed `python run_pipeline.py --skip-fetch`: exited with code `0`, regenerating `final_panel_dataset.csv`, all EDA charts/tables, Models A–E, diagnostics, and `robustness_checks.csv`.
- Executed `.venv/bin/pytest -v`: **23 passed** across:
  - [tests/test_data_pipeline.py](../tests/test_data_pipeline.py) (6 tests: API validation, deduplication, safe logs, reproducibility, bounds validation, custom CSV merge, within-country lag & missing optional columns)
  - [tests/test_econometrics.py](../tests/test_econometrics.py) (5 tests: synthetic DGP slope recovery, HC3 vs classical SEs, VIF collinearity detection, Two-Way FE recovery, insufficient-obs/missing-key errors, robustness pipeline)
  - [tests/test_dashboard.py](../tests/test_dashboard.py) (12 tests: all 6 dashboard pages + `app/main.py` startup, country/year/group/outlier filters, regression builder counterpart guard, CSV download button, and empty-dataset error handling)

---

## 5. Remaining Limitations & Final Readiness

- **Remaining Limitations:** Observational panel methods cannot fully eliminate time-varying endogeneity or reverse causality without external instruments or quasi-experimental variation; WDI energy-share definitions mix final (`EG.FEC.RNEW.ZS`) and primary (`EG.USE.COMM.FO.ZS`) boundaries; and `EG.FEC.RNEW.ZS` lags by 2 years (ending in 2022).
- **Final Readiness:** **Production / Academic Presentation Ready.** All pipelines, econometric specifications, robustness checks, interactive dashboard pages, research reports (Markdown & PDF), and automated QA tests run cleanly and reproducibly.
