# Empirical Assessment of Renewable Energy, Economic Development, and Environmental Sustainability

**Research Report** | **Date:** December 14, 2026 | **Data Coverage:** World Bank WDI (2000–2024, 217 Economies)

---

## 1. Abstract

This study empirically examines the statistical relationships among renewable energy adoption, economic growth, GDP per capita, and carbon dioxide ($\text{CO}_2$) emissions across 217 sovereign economies and territories from 2000 to 2024 using official World Bank World Development Indicators (WDI) panel data ($N = 5{,}425$ country-year observations). Applying pooled Ordinary Least Squares (OLS) with heteroskedasticity-robust (HC3) standard errors alongside two-way country and year fixed-effects (FE) panel regressions with country-clustered standard errors, we evaluate how results shift once cross-country income composition and time-invariant heterogeneity are controlled.

Our findings reveal three key empirical patterns. First, in unadjusted and pooled cross-country regressions, renewable energy share exhibits a negative association with GDP per capita (Model A: $\beta = -262.93$, $p < 0.001$; Model B: $\beta = -0.01731$, $p < 0.001$), reflecting heavy traditional biomass reliance in lower-income developing economies (mean renewable share 40.83% in Developing vs 12.41% in Developed economies). However, within Developed economies (Model B subgroup: $\beta = -0.00178$, $p = 0.312$) and in two-way Country + Year Fixed Effects estimation (Model E1: $\beta = -0.00715$, $p = 0.0560$), this negative level association disappears or ceases to be statistically significant at the 5% level. Second, renewable energy share displays a modest positive conditional association with annual GDP growth (Model C: $\beta = +0.02094$, $p = 0.0041$, $R^2 = 0.0861$). Third, across all environmental specifications, higher renewable energy consumption is consistently associated with lower $\text{CO}_2$ emissions per capita—both in pooled OLS (Model D: $\beta = -0.01002$, $p < 0.001$, $R^2 = 0.9051$) and under two-way Fixed Effects (Model E2: $\beta = -0.00901$, $p = 0.0083$, within $R^2 = 0.7170$), implying that a 1 percentage point increase in renewable energy share is associated with an approximate 0.90% reduction in per-capita $\text{CO}_2$ emissions within countries over time. Because these models rely on observational panel data, all findings represent conditional statistical associations rather than established causal effects.

---

## 2. Introduction

The global energy transition sits at the intersection of climate mitigation and macroeconomic development. Policymakers face a central empirical question: does expanding renewable energy align with sustained economic growth and higher living standards while curbing greenhouse gas emissions, or do structural energy-mix differences across income groups obscure the true relationship?

Raw cross-sectional comparisons often conflate modern clean energy deployment (wind, solar, hydro) in industrialized nations with traditional biomass consumption in low-income economies. Rigorous econometric analysis therefore requires separating cross-sectional income composition from within-country dynamic transitions, testing model assumptions systematically, and distinguishing associational evidence from causal claims.

---

## 3. Research Objectives

1. Construct an automated, reproducible panel dataset from the official World Bank WDI API spanning renewable energy, macroeconomic, environmental, and demographic indicators (2000–2024).
2. Perform transparent data cleaning, missingness auditing, and econometric feature engineering without fabricating or indiscriminately interpolating missing observations.
3. Estimate multiple complementary regression specifications—ranging from bivariate and controlled pooled OLS (HC3) to two-way Country and Year Fixed Effects panel models with country-clustered standard errors.
4. Execute formal statistical diagnostics (VIF, Breusch-Pagan, Jarque-Bera, Durbin-Watson, Ramsey RESET, and Cook's distance) to evaluate and justify estimator choices.
5. Deliver an interactive Streamlit analytics platform and reproducible codebase verified by automated `pytest` QA checks.

---

## 4. Research Questions

- **Primary Question:** How does renewable energy consumption relate to economic growth, GDP per capita, and $\text{CO}_2$ emissions across countries?
- Do countries with greater renewable energy adoption exhibit different economic growth patterns?
- Is renewable energy consumption associated with lower $\text{CO}_2$ emissions per capita?
- Does economic development influence renewable energy adoption?
- How do fossil fuel dependence and energy consumption affect these relationships?
- Are these relationships different between developed and developing economies?
- How have these relationships evolved over time?

---

## 5. Data Sources

All data were collected programmatically from the **World Bank Open Data — World Development Indicators (WDI API v2)** (`https://api.worldbank.org/v2`) on December 14, 2026 (`2026-12-14T07:23:13Z`), covering **217 sovereign economies and territories** (excluding World Bank regional/income aggregates where `region.id == "NA"`) from **2000 to 2024**.

> **Series Substitution Note:** The legacy indicator `EN.ATM.CO2E.PC` returned 0 observations from the live World Bank API because the World Bank retired that legacy code in WDI. The pipeline automatically fell back to the official replacement series `EN.GHG.CO2.PC.CE.AR5` (*Carbon dioxide (CO2) emissions excluding LULUCF per capita, t CO2e/capita*), achieving 93.55% coverage across 203 countries.

---

## 6. Variable Definitions

| Variable | WDI Code | Unit | Coverage % | Countries |
|---|---|---|---:|---:|
| `renewable_energy_pct` | `EG.FEC.RNEW.ZS` | % of total final energy consumption | 86.67% | 212 |
| `renewable_electricity_pct` | `EG.ELC.RNEW.ZS` | % of total electricity output | 81.94% | 209 |
| `fossil_fuel_pct` | `EG.USE.COMM.FO.ZS` | % of total energy consumption | 70.69% | 178 |
| `gdp_pc_const` | `NY.GDP.PCAP.KD` | Constant 2015 US$ | 95.10% | 213 |
| `gdp_growth_pct` | `NY.GDP.MKTP.KD.ZG` | Annual % | 95.26% | 214 |
| `industry_gdp_pct` | `NV.IND.TOTL.ZS` | % of GDP | 90.16% | 207 |
| `trade_openness_pct` | `NE.TRD.GNFS.ZS` | % of GDP | 82.03% | 193 |
| `fdi_gdp_pct` | `BX.KLT.DINV.WD.GD.ZS` | % of GDP | 89.27% | 203 |
| `gross_cap_form_pct` | `NE.GDI.TOTL.ZS` | % of GDP | 78.76% | 185 |
| `inflation_pct` | `FP.CPI.TOTL.ZG` | Annual % | 83.47% | 193 |
| `co2_pc_tons` | `EN.GHG.CO2.PC.CE.AR5` | Metric tons per capita | 93.55% | 203 |
| `energy_use_pc_kgoe` | `EG.USE.PCAP.KG.OE` | kg of oil equivalent per capita | 70.69% | 178 |
| `population` | `SP.POP.TOTL` | Persons | 100.00% | 217 |
| `urban_pop_pct` | `SP.URB.TOTL.IN.ZS` | % of total population | 100.00% | 217 |

Engineered features in `data/processed/final_panel_dataset.csv` (41 columns total) include natural logarithms for strictly positive values (`ln_gdp_pc_const`, `ln_co2_pc_tons`, `ln_energy_use_pc_kgoe`, `ln_population`), year-over-year changes and growth rates (`gdp_pc_growth_calc`, `co2_pc_growth`, `renewable_energy_growth`), energy-mix comparisons (`renewable_minus_fossil_pp`, `renewable_to_fossil_ratio`), and adoption tiers (`renewable_category`).

---

## 7. Data Cleaning Methodology

1. **Deduplication & Typing**: Verified 0 duplicate `(iso3, year)` rows across 5,425 country-year records; standardized ISO3 codes and numeric types.
2. **Bounds Validation**: Checked bounded percentage shares (`[0, 100]`) and strictly positive levels (`gdp_pc_const > 0`, `population > 0`, `co2_pc_tons >= 0`); zero values in `co2_pc_tons` (50 rows) were safely mapped to `NaN` prior to `ln_co2_pc_tons`.
3. **Missing-Data Strategy**: Compared complete-case analysis (4,386 usable core rows, 80.85%) against 1-year forward fill (4,586 rows, 84.53%) and bounded within-country linear interpolation (4,386 rows, 80.85%). Complete-case estimation was retained as the primary strategy to avoid fabricating artificial variation or inducing spurious serial correlation.
4. **Coverage & Outlier Flagging**: Flagged 18 territories/countries with fewer than 5 complete core observations (`has_sufficient_coverage = False`) and marked 3×IQR extreme values (`gdp_growth_pct`: 108; `inflation_pct`: 161; `fdi_gdp_pct`: 247; `co2_pc_tons`: 134; `gdp_pc_const`: 151) without blindly deleting valid macroeconomic episodes.

---

## 8. Exploratory Data Analysis

### Global Summary Statistics (`data/processed/final_panel_dataset.csv`)

| Indicator | $N$ | Mean | Median | Std. Dev. | Q25 | Q75 |
|---|---:|---:|---:|---:|---:|---:|
| `gdp_pc_const` (2015 US$) | 5,159 | 15,741.43 | 5,724.43 | 23,045.49 | 1,926.75 | 20,528.00 |
| `gdp_growth_pct` (%) | 5,168 | 3.33 | 3.52 | 5.98 | 1.22 | 5.80 |
| `renewable_energy_pct` (%) | 4,702 | 29.85 | 19.10 | 29.53 | 4.40 | 50.18 |
| `renewable_electricity_pct` (%) | 4,445 | 29.86 | 16.67 | 31.90 | 2.13 | 53.73 |
| `fossil_fuel_pct` (%) | 3,835 | 65.97 | 75.23 | 29.90 | 46.92 | 90.43 |
| `co2_pc_tons` (t/capita) | 5,075 | 4.86 | 2.31 | 8.83 | 0.58 | 6.11 |
| `energy_use_pc_kgoe` | 3,835 | 2,350.77 | 1,342.04 | 2,872.48 | 536.38 | 2,938.84 |

### Developed vs. Developing Economy Structure

Using World Bank High-Income status (`economy_group == "Developed"` vs `"Developing"`):
- **Developed economies**: Mean GDP per capita = \$35,695.03 (median \$29,974.19); mean renewable energy share = **12.41%** (median 6.50%); mean fossil fuel share = **77.08%**; mean $\text{CO}_2$ per capita = **9.72 t**; mean energy use = **4,759.79 kgoe/capita**.
- **Developing economies**: Mean GDP per capita = \$3,435.36 (median \$2,584.89); mean renewable energy share = **40.83%** (median 35.60%); mean fossil fuel share = **59.59%**; mean $\text{CO}_2$ per capita = **1.89 t**; mean energy use = **967.26 kgoe/capita**.

### Key Correlations (Pearson)
- `ln_gdp_pc_const` correlates strongly with `ln_energy_use_pc_kgoe` ($r = +0.864$), `urban_pop_pct` ($r = +0.727$), `ln_co2_pc_tons` ($r = +0.602$), and `fossil_fuel_pct` ($r = +0.514$), and negatively with `renewable_energy_pct` ($r = -0.688$).
- `ln_co2_pc_tons` correlates strongly with `ln_energy_use_pc_kgoe` ($r = +0.904$) and `fossil_fuel_pct` ($r = +0.768$), and negatively with `renewable_energy_pct` ($r = -0.505$).

---

## 9. Econometric Methodology

Five complementary specifications were estimated:

- **Model A (Baseline GDP OLS, HC3)**: $\text{GDP\_pc}_{it} = \beta_0 + \beta_1 \text{Ren}_{it} + \varepsilon_{it}$
- **Model B (Controlled Log GDP OLS, HC3)**: $\ln(\text{GDP\_pc}_{it}) = \beta_0 + \beta_1 \text{Ren}_{it} + \beta_2 \text{Fossil}_{it} + \beta_3 \text{Energy}_{it} + \beta_4 \text{CapForm}_{it} + \beta_5 \text{Urban}_{it} + \beta_6 \text{Trade}_{it} + \varepsilon_{it}$
- **Model C (Economic Growth OLS, HC3)**: $\text{GDP\_Growth}_{it} = \beta_0 + \beta_1 \text{Ren}_{it} + \beta_2 \text{Fossil}_{it} + \beta_3 \text{CapForm}_{it} + \beta_4 \text{Inflation}_{it} + \beta_5 \text{FDI}_{it} + \beta_6 \text{Urban}_{it} + \varepsilon_{it}$
- **Model D (Environmental Log CO2 OLS, HC3)**: $\ln(\text{CO2\_pc}_{it}) = \beta_0 + \beta_1 \text{Ren}_{it} + \beta_2 \text{Fossil}_{it} + \beta_3 \ln(\text{GDP\_pc}_{it}) + \beta_4 \text{Energy}_{it} + \beta_5 \text{Industry}_{it} + \varepsilon_{it}$
- **Model E1 & E2 (Two-Way Fixed Effects, Country-Clustered SEs)**: Absorbs time-invariant country fixed effects ($\alpha_i$) and global year fixed effects ($\gamma_t$) via `linearmodels.PanelOLS`, with standard errors clustered at the country (`iso3`) level to account for arbitrary within-country serial correlation.

---

## 10. Regression Results

| Model | Estimator | Outcome | $N$ | Countries | $R^2$ | Within $R^2$ | Ren. Coef ($\beta_1$) | SE | $p$-value |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Model A** | OLS (HC3) | `gdp_pc_const` | 4,530 | 209 | 0.1488 | — | -262.93273 | 7.84939 | < 0.001 |
| **Model B** | OLS (HC3) | `ln_gdp_pc_const` | 3,050 | 159 | 0.7638 | — | -0.01731 | 0.00121 | < 0.001 |
| **Model C** | OLS (HC3) | `gdp_growth_pct` | 2,911 | 156 | 0.0861 | — | +0.02094 | 0.00729 | 0.0041 |
| **Model D** | OLS (HC3) | `ln_co2_pc_tons` | 3,182 | 169 | 0.9051 | — | -0.01002 | 0.00157 | < 0.001 |
| **Model E1** | Two-Way FE, Clustered | `ln_gdp_pc_const` | 3,050 | 159 | 0.9920 | 0.1281 | -0.00715 | 0.00374 | 0.0560 |
| **Model E2** | Two-Way FE, Clustered | `ln_co2_pc_tons` | 3,182 | 169 | 0.9937 | 0.7170 | -0.00901 | 0.00341 | 0.0083 |
| **Model B (Developed)** | OLS (HC3) | `ln_gdp_pc_const` | 1,167 | 56 | 0.3378 | — | -0.00178 | 0.00176 | 0.3123 |
| **Model B (Developing)** | OLS (HC3) | `ln_gdp_pc_const` | 1,883 | 103 | 0.7209 | — | -0.00847 | 0.00141 | < 0.001 |
| **Model D (Developed)** | OLS (HC3) | `ln_co2_pc_tons` | 1,174 | 59 | 0.8382 | — | -0.00826 | 0.00119 | < 0.001 |
| **Model D (Developing)** | OLS (HC3) | `ln_co2_pc_tons` | 2,008 | 110 | 0.8853 | — | -0.00436 | 0.00220 | 0.0473 |

---

## 11. Diagnostic Tests

| Diagnostic Test | Model A | Model B | Model C | Model D | Interpretation & Econometric Action |
|---|---|---|---|---|---|
| **Max VIF** | 1.00 | 6.52 | 6.72 | 4.88 | Moderate collinearity between renewable and fossil shares (< 10 threshold); evaluated further by dropping `fossil_fuel_pct` in Robustness R1a–R1b. |
| **Breusch-Pagan** | 99.90 ($p < 0.001$) | 281.62 ($p < 0.001$) | 13.40 ($p = 0.037$) | 159.57 ($p < 0.001$) | Rejects homoskedasticity across all pooled models, justifying **HC3 robust standard errors**. |
| **Jarque-Bera** | 14,596.9 ($p < 0.001$) | 18.47 ($p < 0.001$) | 324,960.6 ($p < 0.001$) | 126,395.7 ($p < 0.001$) | Non-normal heavy tails; asymptotic inference holds at $N \approx 3{,}000+$, aided by log transforms and verified via outlier-exclusion checks (R4a–R4b). |
| **Durbin-Watson** | 0.131 | 0.129 | 1.705 | 0.252 | Strong positive serial correlation in level panels, justifying **country-clustered SEs** in Models E1–E2. |
| **Ramsey RESET** | 52.45 ($p < 0.001$) | 536.26 ($p < 0.001$) | 9.60 ($p = 0.002$) | 821.39 ($p < 0.001$) | Indicates unobserved cross-country heterogeneity / nonlinearity, addressed via **two-way FE** (Model E) and log-energy intensity check (R5). |
| **Max Cook's D** | 0.0139 (188 > $4/n$) | 0.0215 (189 > $4/n$) | 0.0865 (120 > $4/n$) | 0.2530 (193 > $4/n$) | Extreme country-years flagged for sensitivity inspection rather than silently dropped. |

---

## 12. Robustness & Sensitivity Analysis

To test whether the core findings hold under alternative econometric choices, 10 sensitivity specifications were estimated (`outputs/tables/robustness_checks.csv`):

| Check | Dependent | Key Regressor | $N$ | Countries | $R^2$ / Within $R^2$ | Coef | SE | $p$-value |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **R1a: E1 excl. `fossil_fuel_pct`** | `ln_gdp_pc_const` | `renewable_energy_pct` | 3,050 | 159 | 0.1286 | -0.00865 | 0.00204 | < 0.001 |
| **R1b: E2 excl. `fossil_fuel_pct`** | `ln_co2_pc_tons` | `renewable_energy_pct` | 3,182 | 169 | 0.6470 | -0.02823 | 0.00307 | < 0.001 |
| **R2a: E1 using `renewable_electricity_pct`** | `ln_gdp_pc_const` | `renewable_electricity_pct` | 2,958 | 160 | 0.1244 | +0.00184 | 0.00086 | 0.0317 |
| **R2b: E2 using `renewable_electricity_pct`** | `ln_co2_pc_tons` | `renewable_electricity_pct` | 3,058 | 169 | 0.6894 | -0.00082 | 0.00102 | 0.4239 |
| **R3a: E1 with 1-yr lag** | `ln_gdp_pc_const` | `lag1_renewable_energy_pct` | 3,050 | 159 | 0.1340 | -0.00608 | 0.00291 | 0.0366 |
| **R3b: E2 with 1-yr lag** | `ln_co2_pc_tons` | `lag1_renewable_energy_pct` | 3,186 | 169 | 0.7231 | -0.00675 | 0.00253 | 0.0077 |
| **R4a: Model C excl. 3×IQR growth outliers** | `gdp_growth_pct` | `renewable_energy_pct` | 2,883 | 156 | 0.1181 | +0.01636 | 0.00686 | 0.0171 |
| **R4b: E2 excl. 3×IQR CO₂ outliers** | `ln_co2_pc_tons` | `renewable_energy_pct` | 3,096 | 168 | 0.7213 | -0.00901 | 0.00339 | 0.0079 |
| **R5: E2 with `ln_energy_use_pc_kgoe`** | `ln_co2_pc_tons` | `renewable_energy_pct` | 3,182 | 169 | 0.7812 | -0.00830 | 0.00314 | 0.0083 |
| **R6: E2 sufficient coverage ($\ge 5$ yrs)** | `ln_co2_pc_tons` | `renewable_energy_pct` | 3,182 | 169 | 0.7170 | -0.00901 | 0.00341 | 0.0083 |

### Key Robustness Insights
1. **Biomass Confounding Confirmed (R2a vs E1):** Replacing total renewable final energy (`EG.FEC.RNEW.ZS`, which combines traditional solid biomass with modern renewables) with **renewable electricity output (`EG.ELC.RNEW.ZS`)** in Two-Way Fixed Effects flips the GDP per capita slope from negative (`-0.00715`, $p = 0.0560$) to **statistically significant positive (`+0.00184`, $p = 0.0317$)**. This indicates that the negative level association in `EG.FEC.RNEW.ZS` reflects economies transitioning away from traditional biomass as incomes rise, rather than modern clean energy depressing output.
2. **Environmental Consistency (R1b, R3b, R4b, R5, R6):** Across lagged renewables ($\beta = -0.00675$, $p = 0.0077$), log energy intensity ($\beta = -0.00830$, $p = 0.0083$, within $R^2$ rising to 0.7812), outlier exclusion ($\beta = -0.00901$), and dropping `fossil_fuel_pct` ($\beta = -0.02823$, $p < 0.001$), higher renewable final energy share remains consistently associated with lower per-capita $\text{CO}_2$ emissions.
3. **Sample-Selection Transparency:** Although WDI data cover 2000–2024, `EG.FEC.RNEW.ZS` ends in **2022** (`EG.ELC.RNEW.ZS` in **2021**), restricting all estimated regressions to 2000–2022. Requiring `fossil_fuel_pct` and `energy_use_pc_kgoe` reduces country coverage from 209 (Model A) to 159 (Model B/E1) and 169 (Model D/E2), excluding 50 primarily small-island, microstate, and conflict-affected economies.

---

## 13. Economic & Statistical Interpretation (Association vs. Causation)

1. **Statistical Significance vs. Economic Magnitude vs. Causation:**
   - **GDP Level (Models A, B, E1, R2a):** Pooled OLS yields large, precisely estimated negative coefficients ($\beta = -0.01731$, $p < 0.001$), yet Fixed Effects attenuates `EG.FEC.RNEW.ZS` to borderline insignificance ($p = 0.0560$) and modern `EG.ELC.RNEW.ZS` turns slightly positive ($+0.184\%$ per pp, $p = 0.0317$). Economically, modern renewable electricity expansion is compatible with rising GDP per capita, while aggregate `EG.FEC.RNEW.ZS` captures structural biomass decline during industrialization.
   - **GDP Growth (Model C & R4a):** A 10 percentage point higher renewable share corresponds to $+0.21$ pp higher annual GDP growth ($p = 0.0041$; $+0.16$ pp after excluding growth outliers, $p = 0.0171$). Given modest $R^2$ ($0.086$–$0.118$), renewable share explains only a small fraction of cyclical growth variation.
   - **CO₂ Emissions (Models D, E2, R3b, R5):** A 1 percentage point increase in renewable energy share is associated with an approximate **0.83%–0.90% within-country reduction in $\text{CO}_2$ per capita** holding fossil share, GDP per capita, energy intensity, and industry share constant ($p < 0.01$). When `fossil_fuel_pct` is not held constant (R1b), the associated reduction is **2.82% per percentage point** ($p < 0.001$), reflecting direct fossil-fuel displacement.
   - **Why Observational Regression Does Not Establish Causality:** Even with two-way Fixed Effects and 1-year lags, time-varying omitted factors (technology cost declines, environmental regulation, macroeconomic shocks) and reverse causality (wealthier or reforming economies investing in grids) prevent interpreting coefficients as pure causal treatment effects.

---

## 14. Limitations

- **Observational Identification:** Two-way FE removes time-invariant country traits and common annual shocks, not time-varying endogeneity or simultaneity.
- **Indicator Composition & Classifications:** `EG.FEC.RNEW.ZS` blends traditional biomass with modern renewables; `fossil_fuel_pct` (`% of primary energy`) and `renewable_energy_pct` (`% of total final energy`) come from different energy accounting boundaries; and WDI `High income` ("Developed") includes high-income fossil-fuel exporters alongside diversified OECD economies.
- **Unbalanced Coverage:** Complete-case estimation excludes 50 smaller/data-sparse economies when energy-use and fossil-share controls are included, and stops at 2022 due to WDI reporting lags for `EG.FEC.RNEW.ZS`.
- **Linear Functional Form:** Ramsey RESET rejections indicate potential nonlinearities (e.g., Environmental Kuznets Curve curvature) not captured by linear covariates.

---

## 15. Defensible Policy Implications

- **Distinguish Modern Clean Energy from Traditional Biomass:** Policy targets and empirical monitoring should track modern renewable electricity (`EG.ELC.RNEW.ZS`) separately from aggregate renewable final energy (`EG.FEC.RNEW.ZS`) so clean-energy transitions are not obscured by biomass decline in developing economies.
- **Pair Renewable Expansion with Fossil Displacement:** Because within-country $\text{CO}_2$ reductions are over three times larger when fossil-fuel share is allowed to fall alongside renewable expansion (R1b: `-2.82%`/pp vs E2: `-0.90%`/pp), climate policy is most aligned with decarbonization when clean capacity actively displaces fossil generation rather than merely adding to total energy demand.
- **No Evidence of Within-Country Economic Drag from Clean Electricity:** Two-way FE results provide no evidence that expanding renewable electricity share depresses within-country GDP per capita (R2a: $\beta = +0.00184$, $p = 0.0317$).

---

## 16. Conclusion

Across 217 economies from 2000–2024 (regression samples spanning 2000–2022), raw negative cross-country correlations between renewable energy consumption and GDP per capita stem primarily from traditional biomass composition across income groups. Under two-way Country and Year Fixed Effects, modern renewable electricity share exhibits a modest positive association with GDP per capita ($p = 0.0317$), while higher renewable energy share is robustly associated with lower per-capita $\text{CO}_2$ emissions across contemporaneous, lagged, outlier-filtered, and log-energy-intensity specifications ($p < 0.01$).

---

## 17. References

1. World Bank. (2026). *World Development Indicators (WDI) API v2*. https://data.worldbank.org/
2. Seabold, S., & Perktold, J. (2010). *Statsmodels: Econometric and statistical modeling with Python*. Proceedings of the 9th Python in Science Conference.
3. Sheppard, K. (2024). *Linearmodels: Panel data, instrumental variable, and system regression models for Python*. https://bashtage.github.io/linearmodels/
4. Wooldridge, J. M. (2010). *Econometric Analysis of Cross Section and Panel Data* (2nd ed.). MIT Press.
