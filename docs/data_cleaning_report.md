# Data Cleaning & Feature Engineering Report

## 1. Panel Summary
- **Raw merged rows**: 5,425 across 217 economies
- **Duplicate (iso3, year) rows removed**: 0
- **Cleaned panel rows**: 5,425 across 217 economies
- **Year coverage**: 2000–2024
- **Integrity validation passed**: True

## 2. Missingness by Indicator

| Column | Indicator | Unit | Non-Null | Missing % | Countries |
|---|---|---|---:|---:|---:|
| `fossil_fuel_pct` | Fossil Fuel Energy Consumption | % of total energy consumption | 3,835 | 29.31% | 178 |
| `energy_use_pc_kgoe` | Energy Use per Capita | kg of oil equivalent per capita | 3,835 | 29.31% | 178 |
| `gross_cap_form_pct` | Gross Capital Formation | % of GDP | 4,273 | 21.24% | 185 |
| `renewable_electricity_pct` | Renewable Electricity Output | % of total electricity output | 4,445 | 18.06% | 209 |
| `trade_openness_pct` | Trade Openness | % of GDP | 4,450 | 17.97% | 193 |
| `inflation_pct` | Inflation (Consumer Prices) | annual % | 4,528 | 16.53% | 193 |
| `renewable_energy_pct` | Renewable Energy Consumption | % of total final energy consumption | 4,702 | 13.33% | 212 |
| `fdi_gdp_pct` | Foreign Direct Investment (Net Inflows) | % of GDP | 4,843 | 10.73% | 203 |
| `industry_gdp_pct` | Industry Value Added | % of GDP | 4,891 | 9.84% | 207 |
| `co2_pc_tons` | CO2 Emissions per Capita | metric tons per capita | 5,075 | 6.45% | 203 |
| `gdp_pc_const` | GDP per Capita | constant 2015 US$ | 5,159 | 4.90% | 213 |
| `gdp_growth_pct` | GDP Growth | annual % | 5,168 | 4.74% | 214 |
| `population` | Total Population | persons | 5,425 | 0.00% | 217 |
| `urban_pop_pct` | Urban Population | % of total population | 5,425 | 0.00% | 217 |

## 3. Missing-Data Strategy Comparison (Core Variables)

| Strategy | Usable Rows | % of Cleaned Panel | Methodological Note |
|---|---:|---:|---|
| Complete-case (no imputation, primary analysis) | 4,386 | 80.85% | Preserves observed variation without introducing synthetic serial correlation. |
| Country-level 1-year forward fill (comparison only) | 4,586 | 84.53% | Would assume zero YoY change across 1-year gaps; not applied to primary data. |
| Bounded within-country interpolation (limit=2, comparison only) | 4,386 | 80.85% | Would smooth shocks across missing years; not applied to primary data. |

## 4. Country Historical Coverage
- Countries/territories with fewer than 5 complete core observations (`gdp_pc_const`, `renewable_energy_pct`, `co2_pc_tons`): **18** (flagged via `has_sufficient_coverage = False` rather than silently dropped).

## 5. Outlier Flags (3×IQR Rule — Retained in Dataset)

- `gdp_growth_pct`: 108 observations flagged (`is_outlier_gdp_growth_pct`)
- `inflation_pct`: 161 observations flagged (`is_outlier_inflation_pct`)
- `fdi_gdp_pct`: 247 observations flagged (`is_outlier_fdi_gdp_pct`)
- `co2_pc_tons`: 134 observations flagged (`is_outlier_co2_pc_tons`)
- `gdp_pc_const`: 151 observations flagged (`is_outlier_gdp_pc_const`)

## 6. Engineered Features
- **Log transforms** (strictly positive values only; non-positive set to `NaN`): `ln_gdp_pc_const`, `ln_co2_pc_tons`, `ln_energy_use_pc_kgoe`, `ln_population`
- **Growth & YoY dynamics**: `gdp_pc_growth_calc`, `co2_pc_growth`, `renewable_energy_growth`, `yoy_gdp_pc_const`, `yoy_co2_pc_tons`, `yoy_renewable_energy_pct`, `yoy_fossil_fuel_pct`, `yoy_energy_use_pc_kgoe`
- **Categorical & mix metrics**: `renewable_category` (`Low (<15%)`, `Moderate (15-35%)`, `High (35-60%)`, `Very High (>=60%)`), `renewable_minus_fossil_pp`, `renewable_to_fossil_ratio`