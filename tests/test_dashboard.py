"""Automated UI & functional tests for the Streamlit dashboard via AppTest."""

from __future__ import annotations

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent

PAGES = [
    "app/main.py",
    "app/pages/overview.py",
    "app/pages/country_analysis.py",
    "app/pages/economic_analysis.py",
    "app/pages/environmental_analysis.py",
    "app/pages/regression_analysis.py",
    "app/pages/data_explorer.py",
]


@pytest.mark.parametrize("page_path", PAGES)
def test_dashboard_pages_load_cleanly(page_path: str) -> None:
    at = AppTest.from_file(str(ROOT / page_path), default_timeout=25)
    at.run()
    assert not at.exception, f"Exception on {page_path}: {at.exception}"


def test_country_explorer_filters_and_updates() -> None:
    at = AppTest.from_file(str(ROOT / "app/pages/country_analysis.py"), default_timeout=25)
    at.run()
    assert not at.exception
    assert len(at.selectbox) >= 3
    at.selectbox[0].set_value("Germany (DEU)").run()
    assert not at.exception
    assert len(at.metric) == 4


def test_data_explorer_search_and_csv_download() -> None:
    at = AppTest.from_file(str(ROOT / "app/pages/data_explorer.py"), default_timeout=25)
    at.run()
    assert not at.exception
    at.text_input[0].set_value("India").run()
    assert not at.exception
    assert len(at.dataframe) >= 1
    assert any("Download Filtered Dataset" in el.label for el in at.get("download_button"))


def test_overview_and_economic_filters_work() -> None:
    at_ov = AppTest.from_file(str(ROOT / "app/pages/overview.py"), default_timeout=25)
    at_ov.run()
    at_ov.selectbox[0].set_value("Developed").run()
    assert not at_ov.exception
    assert len(at_ov.metric) == 5

    at_ec = AppTest.from_file(str(ROOT / "app/pages/economic_analysis.py"), default_timeout=25)
    at_ec.run()
    at_ec.checkbox[0].set_value(True).run()
    assert not at_ec.exception


def test_regression_builder_blocks_tautological_counterparts() -> None:
    from app.pages.regression_analysis import CANDIDATE_INDEPENDENTS, EXCLUDED_COUNTERPARTS

    excluded = EXCLUDED_COUNTERPARTS["ln_gdp_pc_const"]
    assert "gdp_pc_const" in excluded
    assert "ln_gdp_pc_const" in excluded
    assert "renewable_energy_pct" in CANDIDATE_INDEPENDENTS

    at = AppTest.from_file(str(ROOT / "app/pages/regression_analysis.py"), default_timeout=25)
    at.run()
    assert not at.exception
    at.selectbox[0].set_value("Model D: Environmental Log CO2 Emissions OLS").run()
    assert not at.exception


def test_empty_dataset_triggers_meaningful_error(monkeypatch) -> None:
    import app.utils.data_loader as loader

    st.cache_data.clear()
    monkeypatch.setattr(loader, "FINAL_PANEL_FILENAME", "nonexistent_panel.csv")
    at = AppTest.from_file(str(ROOT / "app/pages/overview.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.error) == 1
    assert "Processed panel dataset not found or empty" in at.error[0].value
    st.cache_data.clear()
