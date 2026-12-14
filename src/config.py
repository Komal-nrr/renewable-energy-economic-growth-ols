"""Central configuration for World Bank indicators, paths, and model specs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_RAW_INDICATORS_DIR = DATA_RAW_DIR / "indicators"
DATA_INTERIM_DIR = BASE_DIR / "data" / "interim"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUTPUTS_DIR = BASE_DIR / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
MODELS_DIR = OUTPUTS_DIR / "models"
REPORTS_DIR = OUTPUTS_DIR / "reports"
TABLES_DIR = OUTPUTS_DIR / "tables"
DOCS_DIR = BASE_DIR / "docs"
NOTEBOOKS_DIR = BASE_DIR / "notebooks"


@dataclass(frozen=True)
class IndicatorSpec:
    """Metadata specification for a World Bank WDI indicator."""

    code: str
    column: str
    label: str
    unit: str
    domain: str
    is_percentage: bool = False
    fallback_code: str | None = None


INDICATOR_SPECS: tuple[IndicatorSpec, ...] = (
    # A. Renewable Energy
    IndicatorSpec(
        code="EG.FEC.RNEW.ZS",
        column="renewable_energy_pct",
        label="Renewable Energy Consumption",
        unit="% of total final energy consumption",
        domain="Renewable Energy",
        is_percentage=True,
    ),
    IndicatorSpec(
        code="EG.ELC.RNEW.ZS",
        column="renewable_electricity_pct",
        label="Renewable Electricity Output",
        unit="% of total electricity output",
        domain="Renewable Energy",
        is_percentage=True,
    ),
    IndicatorSpec(
        code="EG.USE.COMM.FO.ZS",
        column="fossil_fuel_pct",
        label="Fossil Fuel Energy Consumption",
        unit="% of total energy consumption",
        domain="Renewable Energy",
        is_percentage=True,
    ),
    # B. Economic Development
    IndicatorSpec(
        code="NY.GDP.PCAP.KD",
        column="gdp_pc_const",
        label="GDP per Capita",
        unit="constant 2015 US$",
        domain="Economic Development",
    ),
    IndicatorSpec(
        code="NY.GDP.MKTP.KD.ZG",
        column="gdp_growth_pct",
        label="GDP Growth",
        unit="annual %",
        domain="Economic Development",
    ),
    IndicatorSpec(
        code="NV.IND.TOTL.ZS",
        column="industry_gdp_pct",
        label="Industry Value Added",
        unit="% of GDP",
        domain="Economic Development",
        is_percentage=True,
    ),
    IndicatorSpec(
        code="NE.TRD.GNFS.ZS",
        column="trade_openness_pct",
        label="Trade Openness",
        unit="% of GDP",
        domain="Economic Development",
    ),
    IndicatorSpec(
        code="BX.KLT.DINV.WD.GD.ZS",
        column="fdi_gdp_pct",
        label="Foreign Direct Investment (Net Inflows)",
        unit="% of GDP",
        domain="Economic Development",
    ),
    IndicatorSpec(
        code="NE.GDI.TOTL.ZS",
        column="gross_cap_form_pct",
        label="Gross Capital Formation",
        unit="% of GDP",
        domain="Economic Development",
    ),
    IndicatorSpec(
        code="FP.CPI.TOTL.ZG",
        column="inflation_pct",
        label="Inflation (Consumer Prices)",
        unit="annual %",
        domain="Economic Development",
    ),
    # C. Environmental Indicators
    IndicatorSpec(
        code="EN.ATM.CO2E.PC",
        column="co2_pc_tons",
        label="CO2 Emissions per Capita",
        unit="metric tons per capita",
        domain="Environmental",
        fallback_code="EN.GHG.CO2.PC.CE.AR5",
    ),
    IndicatorSpec(
        code="EG.USE.PCAP.KG.OE",
        column="energy_use_pc_kgoe",
        label="Energy Use per Capita",
        unit="kg of oil equivalent per capita",
        domain="Environmental",
    ),
    # D. Demographic Indicators
    IndicatorSpec(
        code="SP.POP.TOTL",
        column="population",
        label="Total Population",
        unit="persons",
        domain="Demographic",
    ),
    IndicatorSpec(
        code="SP.URB.TOTL.IN.ZS",
        column="urban_pop_pct",
        label="Urban Population",
        unit="% of total population",
        domain="Demographic",
        is_percentage=True,
    ),
)

WDI_INDICATORS: dict[str, str] = {spec.code: spec.column for spec in INDICATOR_SPECS}
INDICATOR_BY_COLUMN: dict[str, IndicatorSpec] = {
    spec.column: spec for spec in INDICATOR_SPECS
}

DEFAULT_START_YEAR = 2000
DEFAULT_END_YEAR = 2024
DEFAULT_COUNTRIES: tuple[str, ...] = ("all",)

COUNTRY_META_FILENAME = "country_metadata.csv"
INDICATOR_META_FILENAME = "indicator_metadata.json"
MERGED_INTERIM_FILENAME = "merged_panel.csv"
FINAL_PANEL_FILENAME = "final_panel_dataset.csv"
