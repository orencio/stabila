"""Historical Spanish monetary and national-accounts data source adapters.

This module deliberately does not fetch or cache data; the CLI's source layer
handles transport, retries, provenance hashes and offline access. Returned
observations are as published, not interpolated, and use raw source units.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
from urllib.parse import urlencode


FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv"
WORLD_BANK_API = "https://api.worldbank.org/v2/country/ESP/indicator/"
M3_SPAIN_CODE = "MYAGM3ESM189N"
WDI_SOURCE = 2  # World Development Indicators.

# WDI's historical local-currency amounts are retrospectively denominated in
# EUR using the fixed conversion rate of 166.386 ESP/EUR. FRED's historical
# M3 is reported in nominal Spanish pesetas (not in millions).
# https://datahelpdesk.worldbank.org/knowledgebase/articles/114964

HISTORICAL_WDI = (
    ("real_gdp_es", "Spain real GDP, constant LCU (historical euro-equivalent levels)", "NY.GDP.MKTP.KN"),
    ("nominal_gdp_es", "Spain nominal GDP, current LCU (historical euro-equivalent levels)", "NY.GDP.MKTP.CN"),
    ("nominal_consumption_es_historical", "Spain household and NPISH final consumption, current LCU (historical euro-equivalent levels)", "NE.CON.PRVT.CN"),
    ("real_consumption_es_historical", "Spain household and NPISH final consumption, constant LCU (historical euro-equivalent levels)", "NE.CON.PRVT.KN"),
)


def historical_sources(base: int, end: int) -> list[dict]:
    """Describe the historical Spain inputs plus national CPI for any range.

    Historical national monetary and accounts sources stop in 1998. CPI is
    an independent national price benchmark and covers the requested dates
    irrespective of the Spanish monetary regime.
    """
    if base < 1975 or end < base:
        raise ValueError("Historical source range must start in or after 1975 and end on or after the base year")

    def wdi(key: str, name: str, code: str, stop: int, provider: str = "World Bank WDI") -> dict:
        params = urlencode({"date": f"{base}:{stop}", "format": "json", "per_page": 1000, "source": WDI_SOURCE})
        return {
            "key": key, "name": name, "provider": provider,
            "url": f"{WORLD_BANK_API}{code}?{params}", "monthly": False,
            "ec_key": code, "parser": "worldbank",
        }

    inputs: list[dict] = []
    if base <= 1998:
        stop = min(end, 1998)
        params = urlencode({"id": M3_SPAIN_CODE, "cosd": f"{base}-01-01", "coed": f"{stop}-12-01"})
        inputs.append({
            "key": "m3_stock_es", "name": "Spain M3, monthly stock, Spanish pesetas, not seasonally adjusted",
            "provider": "IMF via FRED", "url": f"{FRED_CSV}?{params}",
            "monthly": True, "ec_key": M3_SPAIN_CODE, "parser": "fred",
        })
        inputs.extend(wdi(key, name, code, stop) for key, name, code in HISTORICAL_WDI)
    inputs.append(wdi("cpi_es", "Spain national consumer price index, annual (2010=100)", "FP.CPI.TOTL", end,
                      "IMF IFS via World Bank WDI"))
    return inputs


def _positive_number(raw: object, context: str) -> float | None:
    if raw is None or (isinstance(raw, str) and raw.strip() in ("", ".")):
        return None
    if isinstance(raw, bool):
        raise ValueError(f"Boolean value is not a numeric observation: {context}")
    try:
        value = float(raw)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"Non-numeric observation: {context}") from exc
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"Observation must be finite and positive: {context}")
    return value


def _parse_fred(payload: bytes, expected_key: str) -> dict[str, tuple[float, str]]:
    """Parse one specifically identified monthly FRED CSV series."""
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig", errors="strict")))
    fields = reader.fieldnames or []
    if len(fields) != 2 or len(set(fields)) != 2 or expected_key not in fields:
        raise ValueError(f"FRED CSV does not identify the expected series: {expected_key}")
    date_column = next(field for field in fields if field != expected_key)
    if date_column not in ("observation_date", "DATE"):
        raise ValueError(f"Unexpected FRED CSV date column: {date_column!r}")

    result: dict[str, tuple[float, str]] = {}
    periods: set[str] = set()
    for row in reader:
        if set(row) != set(fields) or any(row[field] is None for field in fields):
            raise ValueError("Malformed FRED CSV row")
        date = row[date_column].strip()
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])-01", date):
            raise ValueError(f"Unexpected FRED monthly observation date: {date!r}")
        period = date[:7]
        if period in periods:
            raise ValueError(f"Duplicate FRED observation month: {period}")
        periods.add(period)
        value = _positive_number(row[expected_key], period)
        if value is not None:
            result[period] = (value, "")  # The CSV does not provide status flags.
    return result


def _parse_world_bank(payload: bytes, expected_key: str) -> dict[int, tuple[float, str]]:
    """Parse one annual WDI indicator for Spain; reject other series/countries."""
    data = json.loads(payload.decode("utf-8-sig", errors="strict"))
    if (not isinstance(data, list) or len(data) != 2 or
            not isinstance(data[0], dict) or not isinstance(data[1], list)):
        raise ValueError("World Bank response lacks the expected metadata and observations")
    metadata, observations = data
    try:
        if int(metadata["page"]) != 1 or int(metadata["pages"]) != 1:
            raise ValueError("World Bank response is paginated or incomplete")
        if int(metadata["total"]) != len(observations):
            raise ValueError("World Bank observation count does not match the response metadata")
        if "sourceid" in metadata and int(metadata["sourceid"]) != WDI_SOURCE:
            raise ValueError("World Bank response is not from World Development Indicators")
    except (KeyError, TypeError) as exc:
        raise ValueError("World Bank response lacks valid page metadata") from exc

    result: dict[int, tuple[float, str]] = {}
    periods: set[int] = set()
    for row in observations:
        if not isinstance(row, dict) or not isinstance(row.get("indicator"), dict):
            raise ValueError("Malformed World Bank observation")
        if row.get("countryiso3code") != "ESP" or row["indicator"].get("id") != expected_key:
            raise ValueError(f"World Bank response does not match Spain and indicator {expected_key}")
        date = row.get("date")
        if not isinstance(date, str) or not re.fullmatch(r"\d{4}", date):
            raise ValueError(f"Unexpected World Bank annual period: {date!r}")
        year = int(date)
        if year in periods:
            raise ValueError(f"Duplicate World Bank annual observation: {year}")
        periods.add(year)
        if "value" not in row:
            raise ValueError(f"World Bank observation has no value field: {year}")
        value = _positive_number(row["value"], str(year))
        if value is not None:
            flag = row.get("obs_status") or ""
            if not isinstance(flag, str):
                raise ValueError(f"Unexpected World Bank observation status: {year}")
            result[year] = (value, flag.strip())
    return result


def parse_historical(payload: bytes, parser: str, expected_key: str) -> dict:
    """Validate/parse historical data into period -> (positive value, flag).

    Valid null observations are omitted; an otherwise valid unpublished
    period therefore produces an empty mapping. Malformed responses, foreign
    countries, unexpected series, multiple pages and duplicates are errors.
    """
    if parser == "fred":
        return _parse_fred(payload, expected_key)
    if parser == "worldbank":
        return _parse_world_bank(payload, expected_key)
    raise ValueError(f"Unknown historical parser: {parser!r}")
