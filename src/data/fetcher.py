"""Automated World Bank WDI API data collection with retries and metadata capture."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import (
    COUNTRY_META_FILENAME,
    DATA_RAW_DIR,
    DATA_RAW_INDICATORS_DIR,
    DEFAULT_COUNTRIES,
    DEFAULT_END_YEAR,
    DEFAULT_START_YEAR,
    INDICATOR_META_FILENAME,
    INDICATOR_SPECS,
    IndicatorSpec,
)
from src.data.validator import validate_wdi_payload

WDI_API_BASE = "https://api.worldbank.org/v2"


def build_retry_session(total_retries: int = 4, backoff_factor: float = 0.8) -> requests.Session:
    """Create a requests Session configured with exponential backoff retries."""
    session = requests.Session()
    retry = Retry(
        total=total_retries,
        read=total_retries,
        connect=total_retries,
        backoff_factor=backoff_factor,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def fetch_wdi_country_metadata(
    session: requests.Session | None = None,
    output_path: Path | None = None,
    timeout: int = 30,
) -> pd.DataFrame:
    """Fetch country metadata from World Bank API, excluding aggregate regions."""
    http = session or build_retry_session()
    url = f"{WDI_API_BASE}/country"
    rows: list[dict[str, str]] = []
    page = 1

    while True:
        resp = http.get(url, params={"format": "json", "per_page": 500, "page": page}, timeout=timeout)
        resp.raise_for_status()
        meta, entries = validate_wdi_payload(resp.json(), context="Country metadata")
        for entry in entries:
            region_id = (entry.get("region") or {}).get("id", "")
            if region_id == "NA":
                continue
            income_val = (entry.get("incomeLevel") or {}).get("value", "")
            economy_group = "Developed" if income_val == "High income" else "Developing"
            rows.append(
                {
                    "iso3": entry["id"],
                    "iso2": entry.get("iso2Code", ""),
                    "country_name": entry["name"],
                    "region": (entry.get("region") or {}).get("value", ""),
                    "income_level": income_val,
                    "economy_group": economy_group,
                    "lending_type": (entry.get("lendingType") or {}).get("value", ""),
                }
            )
        if page >= int(meta.get("pages", 1)):
            break
        page += 1

    df = pd.DataFrame(rows).drop_duplicates(subset=["iso3"]).sort_values("iso3").reset_index(drop=True)
    target = output_path or (DATA_RAW_DIR / COUNTRY_META_FILENAME)
    target.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target, index=False)
    return df


def fetch_indicator_metadata(
    indicator_code: str,
    session: requests.Session | None = None,
    timeout: int = 30,
) -> dict[str, str]:
    """Fetch official indicator metadata (name, source, description) from World Bank."""
    http = session or build_retry_session()
    url = f"{WDI_API_BASE}/indicator/{indicator_code}"
    resp = http.get(url, params={"format": "json"}, timeout=timeout)
    resp.raise_for_status()
    _, entries = validate_wdi_payload(resp.json(), context=f"Indicator metadata ({indicator_code})")
    if not entries:
        return {"code": indicator_code, "name": "", "source": "", "source_note": ""}

    item = entries[0]
    return {
        "code": item.get("id", indicator_code),
        "name": item.get("name", ""),
        "source": (item.get("source") or {}).get("value", ""),
        "source_organization": item.get("sourceOrganization", ""),
        "source_note": item.get("sourceNote", ""),
    }


def fetch_wdi_indicator(
    indicator_code: str,
    column_name: str,
    countries: Iterable[str] = DEFAULT_COUNTRIES,
    start_year: int = DEFAULT_START_YEAR,
    end_year: int = DEFAULT_END_YEAR,
    session: requests.Session | None = None,
    timeout: int = 30,
) -> pd.DataFrame:
    """Fetch a single WDI indicator across all pages into a standardized long DataFrame."""
    http = session or build_retry_session()
    country_str = ";".join(countries)
    url = f"{WDI_API_BASE}/country/{country_str}/indicator/{indicator_code}"
    records: list[dict] = []
    page = 1

    while True:
        params = {
            "format": "json",
            "date": f"{start_year}:{end_year}",
            "per_page": 10000,
            "page": page,
        }
        resp = http.get(url, params=params, timeout=timeout)
        resp.raise_for_status()
        meta, data = validate_wdi_payload(resp.json(), context=f"Indicator {indicator_code} p.{page}")

        for row in data:
            iso3 = row.get("countryiso3code")
            if not iso3:
                continue
            records.append(
                {
                    "iso3": iso3,
                    "country_name": (row.get("country") or {}).get("value", ""),
                    "year": int(row["date"]),
                    "value": row.get("value"),
                }
            )

        total_pages = int(meta.get("pages", 1))
        if page >= total_pages:
            break
        page += 1

    df = pd.DataFrame(records, columns=["iso3", "country_name", "year", "value"])
    if not df.empty:
        df = df.rename(columns={"value": column_name})
    else:
        df = pd.DataFrame(columns=["iso3", "country_name", "year", column_name])
    return df


def collect_all_indicators(
    specs: Sequence[IndicatorSpec] = INDICATOR_SPECS,
    countries: Iterable[str] = DEFAULT_COUNTRIES,
    start_year: int = DEFAULT_START_YEAR,
    end_year: int = DEFAULT_END_YEAR,
    raw_indicators_dir: Path = DATA_RAW_INDICATORS_DIR,
    raw_dir: Path = DATA_RAW_DIR,
) -> dict[str, dict]:
    """Fetch every configured WDI indicator independently, falling back only if primary is empty."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_indicators_dir.mkdir(parents=True, exist_ok=True)
    session = build_retry_session()

    country_meta = fetch_wdi_country_metadata(
        session=session, output_path=raw_dir / COUNTRY_META_FILENAME
    )
    valid_iso3 = set(country_meta["iso3"])

    metadata_report: dict[str, dict] = {
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "start_year": start_year,
        "end_year": end_year,
        "countries_in_metadata": int(len(valid_iso3)),
        "indicators": {},
    }

    for spec in specs:
        print(f"Fetching {spec.code} ({spec.column})...", flush=True)
        used_code = spec.code
        fallback_used = False
        try:
            df = fetch_wdi_indicator(
                indicator_code=spec.code,
                column_name=spec.column,
                countries=countries,
                start_year=start_year,
                end_year=end_year,
                session=session,
            )
            non_null = int(df[spec.column].notna().sum()) if not df.empty else 0
        except Exception as exc:
            df = pd.DataFrame(columns=["iso3", "country_name", "year", spec.column])
            non_null = 0
            primary_error = str(exc)
        else:
            primary_error = None

        if non_null == 0 and spec.fallback_code:
            fallback_df = fetch_wdi_indicator(
                indicator_code=spec.fallback_code,
                column_name=spec.column,
                countries=countries,
                start_year=start_year,
                end_year=end_year,
                session=session,
            )
            if int(fallback_df[spec.column].notna().sum()) > 0:
                df = fallback_df
                used_code = spec.fallback_code
                fallback_used = True
                non_null = int(df[spec.column].notna().sum())

        # Keep only sovereign/territory entries present in country metadata (excluding aggregates)
        if valid_iso3 and not df.empty:
            df = df[df["iso3"].isin(valid_iso3)].copy()

        df = df.sort_values(["iso3", "year"]).reset_index(drop=True)
        raw_file = raw_indicators_dir / f"{spec.column}.csv"
        df.to_csv(raw_file, index=False)

        try:
            api_meta = fetch_indicator_metadata(used_code, session=session)
        except Exception:
            api_meta = {"code": used_code, "name": spec.label, "source": "World Bank WDI", "source_note": ""}

        country_non_null = int(df[spec.column].notna().sum())
        total_rows = int(len(df))
        coverage_pct = round((country_non_null / total_rows * 100), 2) if total_rows else 0.0
        countries_with_data = int(df.loc[df[spec.column].notna(), "iso3"].nunique()) if total_rows else 0

        metadata_report["indicators"][spec.column] = {
            "requested_code": spec.code,
            "used_code": used_code,
            "fallback_used": fallback_used,
            "primary_error": primary_error,
            "label": spec.label,
            "unit": spec.unit,
            "domain": spec.domain,
            "raw_file": str(raw_file.relative_to(raw_dir.parent.parent)),
            "total_country_year_rows": total_rows,
            "non_null_observations": country_non_null,
            "coverage_pct": coverage_pct,
            "countries_with_data": countries_with_data,
            "api_metadata": api_meta,
        }

    (raw_dir / INDICATOR_META_FILENAME).write_text(
        json.dumps(metadata_report, indent=2), encoding="utf-8"
    )
    write_collection_report(metadata_report)
    return metadata_report


def write_collection_report(
    metadata_report: dict | None = None,
    raw_dir: Path = DATA_RAW_DIR,
    output_path: Path | None = None,
) -> Path:
    """Generate docs/data_collection_report.md from indicator_metadata.json."""
    from src.config import DOCS_DIR

    if metadata_report is None:
        meta_path = raw_dir / INDICATOR_META_FILENAME
        metadata_report = json.loads(meta_path.read_text(encoding="utf-8"))

    target = output_path or (DOCS_DIR / "data_collection_report.md")
    target.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Data Source & Collection Report",
        "",
        f"- **Primary Source**: World Bank Open Data — World Development Indicators (WDI API v2)",
        f"- **Collection Timestamp (UTC)**: {metadata_report.get('collected_at_utc', 'N/A')}",
        f"- **Year Range Requested**: {metadata_report.get('start_year')}–{metadata_report.get('end_year')}",
        f"- **Sovereign Economies / Territories (Excl. Aggregates)**: {metadata_report.get('countries_in_metadata')}",
        "",
        "## Indicator Inventory & Coverage",
        "",
        "| Column | Requested Code | Used Code | Domain | Unit | Non-Null Obs | Coverage % | Countries |",
        "|---|---|---|---|---|---:|---:|---:|",
    ]
    notes: list[str] = []
    for col, info in metadata_report.get("indicators", {}).items():
        lines.append(
            f"| `{col}` | `{info['requested_code']}` | `{info['used_code']}` | {info['domain']} | {info['unit']} | {info['non_null_observations']:,} | {info['coverage_pct']:.2f}% | {info['countries_with_data']} |"
        )
        if info.get("fallback_used"):
            notes.append(
                f"- `{col}`: Requested legacy code `{info['requested_code']}` returned 0 observations from the World Bank API; automatically retrieved official replacement series `{info['used_code']}` ({info['api_metadata'].get('name', info['label'])})."
            )

    if notes:
        lines.extend(["", "## Collection Notes & Series Substitutions", "", *notes])

    target.write_text("\n".join(lines), encoding="utf-8")
    return target
