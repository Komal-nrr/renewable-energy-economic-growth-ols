# Data Source & Collection Report

- **Primary Source**: World Bank Open Data — World Development Indicators (WDI API v2)
- **Collection Timestamp (UTC)**: 2026-12-14T07:23:13.631932+00:00
- **Year Range Requested**: 2000–2024
- **Sovereign Economies / Territories (Excl. Aggregates)**: 217

## Indicator Inventory & Coverage

| Column | Requested Code | Used Code | Domain | Unit | Non-Null Obs | Coverage % | Countries |
|---|---|---|---|---|---:|---:|---:|
| `renewable_energy_pct` | `EG.FEC.RNEW.ZS` | `EG.FEC.RNEW.ZS` | Renewable Energy | % of total final energy consumption | 4,702 | 86.67% | 212 |
| `renewable_electricity_pct` | `EG.ELC.RNEW.ZS` | `EG.ELC.RNEW.ZS` | Renewable Energy | % of total electricity output | 4,445 | 81.94% | 209 |
| `fossil_fuel_pct` | `EG.USE.COMM.FO.ZS` | `EG.USE.COMM.FO.ZS` | Renewable Energy | % of total energy consumption | 3,835 | 70.69% | 178 |
| `gdp_pc_const` | `NY.GDP.PCAP.KD` | `NY.GDP.PCAP.KD` | Economic Development | constant 2015 US$ | 5,159 | 95.10% | 213 |
| `gdp_growth_pct` | `NY.GDP.MKTP.KD.ZG` | `NY.GDP.MKTP.KD.ZG` | Economic Development | annual % | 5,168 | 95.26% | 214 |
| `industry_gdp_pct` | `NV.IND.TOTL.ZS` | `NV.IND.TOTL.ZS` | Economic Development | % of GDP | 4,891 | 90.16% | 207 |
| `trade_openness_pct` | `NE.TRD.GNFS.ZS` | `NE.TRD.GNFS.ZS` | Economic Development | % of GDP | 4,450 | 82.03% | 193 |
| `fdi_gdp_pct` | `BX.KLT.DINV.WD.GD.ZS` | `BX.KLT.DINV.WD.GD.ZS` | Economic Development | % of GDP | 4,843 | 89.27% | 203 |
| `gross_cap_form_pct` | `NE.GDI.TOTL.ZS` | `NE.GDI.TOTL.ZS` | Economic Development | % of GDP | 4,273 | 78.76% | 185 |
| `inflation_pct` | `FP.CPI.TOTL.ZG` | `FP.CPI.TOTL.ZG` | Economic Development | annual % | 4,528 | 83.47% | 193 |
| `co2_pc_tons` | `EN.ATM.CO2E.PC` | `EN.GHG.CO2.PC.CE.AR5` | Environmental | metric tons per capita | 5,075 | 93.55% | 203 |
| `energy_use_pc_kgoe` | `EG.USE.PCAP.KG.OE` | `EG.USE.PCAP.KG.OE` | Environmental | kg of oil equivalent per capita | 3,835 | 70.69% | 178 |
| `population` | `SP.POP.TOTL` | `SP.POP.TOTL` | Demographic | persons | 5,425 | 100.00% | 217 |
| `urban_pop_pct` | `SP.URB.TOTL.IN.ZS` | `SP.URB.TOTL.IN.ZS` | Demographic | % of total population | 5,425 | 100.00% | 217 |

## Collection Notes & Series Substitutions

- `co2_pc_tons`: Requested legacy code `EN.ATM.CO2E.PC` returned 0 observations from the World Bank API; automatically retrieved official replacement series `EN.GHG.CO2.PC.CE.AR5` (Carbon dioxide (CO2) emissions excluding LULUCF per capita (t CO2e/capita)).