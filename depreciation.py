#!/usr/bin/env python3
"""Annual estimates of retained euro value and purchasing-power comparisons.

English edition. Requires Python 3.10+ and only the standard
library. Run with --help for options. For a cumulative model cost factor F
relative to the base year, equivalent_amount_eur = base_amount / F. This is
the estimated remaining value of the original nominal amount, expressed in
base-year euros, not the current amount needed to preserve purchasing power.
If value falls by exactly 1% per year, EUR 1,000 becomes EUR 990 in year one
and EUR 980.10 in year two. A 1% increase in prices is instead a loss of
1 - 1/1.01, or approximately 0.9901% of purchasing power. The separate
annual_inflation_pct field measures the selected model's change in cost
from the previous year.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from lib.historical_sources import historical_sources, parse_historical

PROJECT_ROOT = Path(__file__).resolve().parent
VERSION = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()
ECB = "https://data-api.ecb.europa.eu/service/data/BSI/"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
M3_INDEX_KEY = "M.U2.Y.V.M30.X.I.U2.2300.Z01.E"
M3_STOCK_KEY = "M.U2.Y.V.M30.X.1.U2.2300.Z01.E"
CURRENT_YEAR = dt.date.today().year
FIRST_YEAR = 1975
EURO_YEAR = 1999
HICP_FIRST_YEAR = 1996


class DataError(RuntimeError):
    """Data download, format or validation error."""


@dataclass(frozen=True)
class Observation:
    value: float
    flag: str = ""


@dataclass(frozen=True)
class Source:
    key: str
    name: str
    provider: str
    url: str
    monthly: bool = False
    ec_key: str = ""
    parser: str = ""


def sources(base: int, end: int) -> list[Source]:
    modern_base = max(base, EURO_YEAR - 1)

    def ecb(key: str, name: str, series: str) -> Source:
        params = urlencode({"startPeriod": f"{modern_base}-01", "endPeriod": f"{end}-12", "format": "csvdata"})
        return Source(key, name, "ECB", f"{ECB}{series}?{params}", True, series)

    def est(key: str, name: str, dataset: str, **filters: str) -> Source:
        start = max(base, HICP_FIRST_YEAR) if key in ("hicp_ea", "hicp_es") else modern_base
        params = urlencode({"lang": "EN", "freq": "A", **filters,
                            "sinceTimePeriod": str(start), "untilTimePeriod": str(end)})
        return Source(key, name, "Eurostat", f"{EUROSTAT}{dataset}?{params}")

    modern = [
        ecb("m3_index", "M3, adjusted index of notional stocks, euro area", M3_INDEX_KEY),
        est("real_gdp_ea", "Euro area real GDP, volume index 2020=100", "nama_10_gdp",
            unit="CLV_I20", na_item="B1GQ", geo="EA"),
        ecb("m3_stock", "Euro area M3, month-end stock, EUR millions", M3_STOCK_KEY),
        est("nominal_gdp_ea", "Euro area nominal GDP, EUR millions", "nama_10_gdp",
            unit="CP_MEUR", na_item="B1GQ", geo="EA"),
        est("hicp_es", "Spain all-items HICP, annual average, 2025=100", "prc_hicp_ainr",
            unit="INX_A_AVG", coicop18="TOTAL", geo="ES"),
        est("hicp_ea", "Euro area all-items HICP, annual average, 2025=100", "prc_hicp_ainr",
            unit="INX_A_AVG", coicop18="TOTAL", geo="EA"),
        est("nominal_consumption_es", "Spain household and NPISH final consumption, EUR millions", "nama_10_gdp",
            unit="CP_MEUR", na_item="P31_S14_S15", geo="ES"),
        est("real_consumption_es", "Spain household and NPISH final consumption, volume index 2020=100", "nama_10_gdp",
            unit="CLV_I20", na_item="P31_S14_S15", geo="ES"),
    ]
    return [
        s for s in modern if (
            end >= HICP_FIRST_YEAR if s.key in ("hicp_es", "hicp_ea") else end >= EURO_YEAR
        )
    ] + [Source(**description) for description in historical_sources(base, end)]


# Cost-factor exponents: a ratio uses +1/-1. The amount and value-index
# columns use the reciprocal of each cost factor. The other models are
# independent comparisons, not additions to the primary model.
MODELS: dict[str, dict[str, int]] = {
    "monetary": {"m3_index": 1, "real_gdp_ea": -1},
    "hicp-es": {"hicp_es": 1},
    "hicp-ea": {"hicp_ea": 1},
    "consumption-deflator": {"nominal_consumption_es": 1, "real_consumption_es": -1},
    "gdp-deflator-ea": {"nominal_gdp_ea": 1, "real_gdp_ea": -1},
    "gross-m3": {"m3_index": 1},
    "cpi-es": {"cpi_es": 1},
}
HISTORICAL_MODELS = {
    **MODELS,
    "monetary": {"m3_stock_es": 1, "real_gdp_es": -1},
    "consumption-deflator": {"nominal_consumption_es_historical": 1, "real_consumption_es_historical": -1},
    "gdp-deflator-ea": {"nominal_gdp_es": 1, "real_gdp_es": -1},
    "gross-m3": {"m3_stock_es": 1},
}
RETAINED_MODELS = {
    model: {key: -exponent for key, exponent in weights.items()}
    for model, weights in MODELS.items()
}
MODEL_COLUMNS = {
    "monetary": "monetary_amount_eur",
    "hicp-es": "hicp_es_amount_eur",
    "hicp-ea": "hicp_ea_amount_eur",
    "consumption-deflator": "consumption_deflator_es_amount_eur",
    "gdp-deflator-ea": "gdp_deflator_ea_amount_eur",
    "gross-m3": "gross_m3_amount_eur",
    "cpi-es": "cpi_es_amount_eur",
}

SOURCE_KEYS = (
    "m3_index", "real_gdp_ea", "m3_stock", "nominal_gdp_ea", "hicp_es",
    "hicp_ea", "nominal_consumption_es", "real_consumption_es",
    "m3_stock_es", "real_gdp_es", "nominal_gdp_es",
    "nominal_consumption_es_historical", "real_consumption_es_historical", "cpi_es",
)


def weights_for(model: str, year: int) -> dict[str, int]:
    """Cost weights for the year or the annual transition ending in that year."""
    return (HISTORICAL_MODELS if year < EURO_YEAR else MODELS)[model]


def number(raw: object) -> float | None:
    if raw is None or str(raw).strip() in ("", ":", "NaN", "nan", "NA", "N/A"):
        return None
    try:
        n = float(raw)
    except (ValueError, TypeError) as exc:
        raise DataError(f"Non-numeric observation: {raw!r}") from exc
    if not math.isfinite(n):
        return None
    if n <= 0:
        raise DataError(f"Non-positive index/stock: {n}")
    return n


def flags_join(items: list[str]) -> str:
    return " ".join(sorted({s for s in items if s and s not in ("A", "normal")}))


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def cache_paths(source: Source, cache: Path) -> tuple[Path, Path]:
    fingerprint = hashlib.sha256(source.url.encode()).hexdigest()[:16]
    path = cache / f"{source.key}_{fingerprint}.{ 'csv' if source.monthly else 'json'}"
    return path, path.with_suffix(path.suffix + ".meta.json")


def decode(payload: bytes) -> str:
    return payload.decode("utf-8-sig", errors="strict")


def parse_source(payload: bytes, source: Source) -> dict[str | int, Observation]:
    if source.parser:
        try:
            return {period: Observation(value, flag)
                    for period, (value, flag) in parse_historical(payload, source.parser, source.ec_key).items()}
        except ValueError as exc:
            raise DataError(str(exc)) from exc
    return parse_ecb(payload, source.ec_key) if source.monthly else parse_eurostat(payload)


def get_cached(source: Source, cache: Path, offline: bool, timeout: float, retries: int) -> tuple[bytes, dict]:
    path, meta_path = cache_paths(source, cache)
    if offline:
        if not path.is_file() or not meta_path.is_file():
            fingerprint = hashlib.sha256(source.url.encode()).hexdigest()[:16]
            candidates = sorted(cache.glob(f"*_{fingerprint}{path.suffix}"))
            candidates = [candidate for candidate in candidates
                          if candidate.is_file() and candidate.with_suffix(candidate.suffix + ".meta.json").is_file()]
            if len(candidates) == 1:
                path = candidates[0]
                meta_path = path.with_suffix(path.suffix + ".meta.json")
        if not path.is_file() or not meta_path.is_file():
            raise DataError(f"No cached response for {source.key} ({path.name})")
        data = path.read_bytes()
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("url") != source.url or meta.get("sha256") != hashlib.sha256(data).hexdigest():
            raise DataError(f"Cache integrity failure or URL mismatch: {path.name}")
        # Read the legacy timestamp key without exposing it in the new schema.
        return data, {"url": meta["url"],
                      "downloaded_utc": meta.get("downloaded_utc", meta.get("fecha_descarga_utc")),
                      "sha256": meta["sha256"], "mode": "offline", "cache_file": str(path)}

    if source.monthly:
        accept = "text/csv"
    else:
        accept = "application/json"
    request = Request(source.url, headers={"Accept": accept, "User-Agent": f"EuroDepreciation/{VERSION}"})
    for attempt in range(retries + 1):
        try:
            with urlopen(request, timeout=timeout) as response:
                data = response.read()
            if not data:
                raise DataError(f"Empty response: {source.key}")
            # Validate the format and series BEFORE overwriting any previous cache.
            parse_source(data, source)
            cache.mkdir(parents=True, exist_ok=True)
            meta = {"url": source.url, "downloaded_utc": utc_now(),
                    "sha256": hashlib.sha256(data).hexdigest(), "mode": "online", "cache_file": str(path)}
            path.write_bytes(data)
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            return data, meta
        except HTTPError as exc:
            if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt == retries:
                raise DataError(f"HTTP {exc.code}: {source.key}") from exc
        except (URLError, TimeoutError, ConnectionError) as exc:
            if attempt == retries:
                raise DataError(f"Could not retrieve {source.key}: {exc}") from exc
        time.sleep(min(2 ** attempt, 8))
    raise DataError(f"Download failed: {source.key}")


def parse_ecb(payload: bytes, expected_key: str) -> dict[str, Observation]:
    reader = csv.DictReader(io.StringIO(decode(payload)))
    if not reader.fieldnames or not {"TIME_PERIOD", "OBS_VALUE"}.issubset(reader.fieldnames):
        raise DataError("ECB CSV lacks TIME_PERIOD/OBS_VALUE")
    result: dict[str, Observation] = {}
    for row in reader:
        if row.get("KEY") and row["KEY"] not in (expected_key, "BSI." + expected_key):
            raise DataError(f"ECB returned a different series key: {row['KEY']}")
        period = (row.get("TIME_PERIOD") or "").strip()
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", period):
            raise DataError(f"Unexpected monthly period: {period!r}")
        value = number(row.get("OBS_VALUE"))
        if value is None:
            continue
        if period in result:
            raise DataError(f"Duplicate month in ECB data: {period}")
        result[period] = Observation(value, (row.get("OBS_STATUS") or "").strip())
    if not result:
        raise DataError("ECB CSV has no valid observations")
    return result


def sparse_get(container: dict | list, index: int):
    if isinstance(container, list):
        if index < len(container):
            return container[index]
        return None
    return container.get(str(index), container.get(index))


def parse_eurostat(payload: bytes) -> dict[int, Observation]:
    """JSON-stat filtered to one series, with the time dimension in any position."""
    try:
        root = json.loads(decode(payload))
        ids, sizes = root["id"], root["size"]
        dims, vals = root["dimension"], root["value"]
        time_position = ids.index("time")
        index = dims["time"]["category"]["index"]
        if isinstance(index, list):
            index = {x: i for i, x in enumerate(index)}
        status = root.get("status", {})
        if len(ids) != len(sizes) or any(s != 1 for i, s in enumerate(sizes) if i != time_position):
            raise DataError("Eurostat returned more than one series; check the filters")
        if not isinstance(vals, (list, dict)) or not isinstance(status, (list, dict)):
            raise DataError("JSON-stat has an unexpected value/status structure")
    except (ValueError, KeyError, TypeError) as exc:
        raise DataError("Eurostat response is not valid JSON-stat") from exc
    stride = math.prod(sizes[time_position + 1:])
    result: dict[int, Observation] = {}
    for period, position in index.items():
        if not re.fullmatch(r"\d{4}", period):
            raise DataError(f"Non-annual Eurostat period: {period!r}")
        cell = position * stride
        value = number(sparse_get(vals, cell))
        if value is not None:
            result[int(period)] = Observation(value, str(sparse_get(status, cell) or ""))
    if not result:
        raise DataError("Eurostat has no valid annual observations")
    return result


def annualize(monthly: dict[str, Observation], base: int, end: int) -> tuple[dict[int, Observation], dict[int, int]]:
    """Arithmetic mean of twelve month-end observations; never use partial years."""
    annual: dict[int, Observation] = {}
    counts: dict[int, int] = {}
    for year in range(base, end + 1):
        obs = [monthly[f"{year}-{m:02d}"] for m in range(1, 13) if f"{year}-{m:02d}" in monthly]
        counts[year] = len(obs)
        if len(obs) == 12:
            annual[year] = Observation(fmean(x.value for x in obs), flags_join([x.flag for x in obs]))
    return annual, counts


def model_factor(data: dict[str, dict[int, Observation]], model: str, year: int, base: int,
                 *, chain: bool | None = None) -> float | None:
    """Cost factor: endpoint ratio within one regime, annual chain across 1999."""
    def ratio(weights: dict[str, int], first: int, last: int) -> float | None:
        result = 1.0
        for key, exponent in weights.items():
            series = data.get(key, {})
            if first not in series or last not in series:
                return None
            result *= (series[last].value / series[first].value) ** exponent
        return result

    if chain is None:
        chain = base < EURO_YEAR <= year
    if not chain:
        return ratio(weights_for(model, base), base, year)
    if ratio(weights_for(model, base), base, base) is None:
        return None
    result = 1.0
    for current in range(base + 1, year + 1):
        factor = ratio(weights_for(model, current), current - 1, current)
        if factor is None:
            return None
        result *= factor
    return result


def annual_change(new: float | None, old: float | None) -> float | None:
    if new is None or old is None:
        return None
    return 100 * (new / old - 1)


def make_rows(data: dict[str, dict[int, Observation]], counts: dict[str, dict[int, int]],
              base: int, end: int, amount: float, model: str, today_year: int) -> list[dict]:
    if model_factor(data, model, base, base) is None:
        raise DataError(f"Base year {base} lacks required data for model {model!r}")
    rows = []
    prior_amount = None
    prior_cost_factor = None
    previous_values: dict[str, float | None] = {}
    keys = SOURCE_KEYS
    chain = base < EURO_YEAR <= end
    for year in range(base, end + 1):
        historical = year < EURO_YEAR
        money_key = "m3_stock_es" if historical else "m3_index"
        gdp_key = "real_gdp_es" if historical else "real_gdp_ea"
        vals = {k: data.get(k, {}).get(year) for k in keys}
        raw = {k: v.value if v is not None else None for k, v in vals.items()}
        cost_factors = {m: model_factor(data, m, year, base, chain=chain) for m in MODELS}
        retained_factors = {
            name: 1.0 / factor if factor is not None else None
            for name, factor in cost_factors.items()
        }
        result = amount * retained_factors[model] if retained_factors[model] is not None else None
        # Complete source data are not necessarily final; preserve flags.
        flag_dates = {(k, base) for k in weights_for(model, base)}
        if chain:
            flag_dates.update((k, y) for transition in range(base + 1, year + 1)
                              for k in weights_for(model, transition)
                              for y in (transition - 1, transition))
        else:
            flag_dates.update((k, year) for k in weights_for(model, year))
        model_flags = flags_join([data[k][y].flag for k, y in flag_dates if y in data.get(k, {})])
        if result is None:
            state = "pending"
        elif year >= today_year or re.search(r"[pebu]", model_flags.lower()):
            state = "provisional_or_flagged"
        elif model_flags:
            state = "published_with_flag"
        else:
            state = "published_subject_to_revision"
        row: dict = {
            "year": year, "equivalent_amount_eur": result,
            "annual_change_pct": annual_change(result, prior_amount),
            "cumulative_change_pct": annual_change(result, amount),
            "model_value_loss_pct": (1 - result / amount) * 100 if result is not None else None,
            "model_index_base100": retained_factors[model] * 100 if retained_factors[model] is not None else None,
            "model": model, "indices_used": " ; ".join(f"{k}:{-e:+d}" for k, e in weights_for(model, year).items()),
            "data_status": state, "model_flags": model_flags,
            "m3_months_available": counts.get(money_key, {}).get(year, 0),
            "m3_stock_months_available": counts.get("m3_stock_es" if historical else "m3_stock", {}).get(year, 0),
        }
        for k in keys:
            row[k] = raw[k]
            row[k + "_change_pct"] = annual_change(raw[k], previous_values.get(k))
            row[k + "_flag"] = vals[k].flag if vals[k] else ""
        for name, col in MODEL_COLUMNS.items():
            retained = retained_factors[name]
            row[col] = amount * retained if retained is not None else None
            row[col.removesuffix("_amount_eur") + "_index_base100"] = (
                retained * 100 if retained is not None else None)
        observed, predicted = retained_factors["hicp-es"], retained_factors["monetary"]
        row["monetary_vs_hicp_difference_pct"] = annual_change(predicted, observed)
        # GDP / average M3 stock, expressed in the same currency and unit.
        if historical:
            nominal, stock = raw["nominal_gdp_es"], raw["m3_stock_es"]
            row["approx_m3_velocity"] = nominal / (stock / 166.386) if nominal is not None and stock is not None else None
            row["approx_m3_velocity_status"] = ("Spain GDP in retrospective EUR / M3 converted from ESP at 166.386 ESP/EUR"
                                                if row["approx_m3_velocity"] is not None else "missing Spain GDP or M3")
        else:
            row["approx_m3_velocity"] = (raw["nominal_gdp_ea"] / raw["m3_stock"]
                                         if raw["nominal_gdp_ea"] is not None and raw["m3_stock"] is not None else None)
            row["approx_m3_velocity_status"] = ("Euro area GDP / M3, both in EUR millions"
                                                if row["approx_m3_velocity"] is not None else "missing euro area GDP or M3")
        # Exact identity using adjusted series, not another factor to add to the model.
        d, m = cost_factors["gdp-deflator-ea"], cost_factors["monetary"]
        row["implied_velocity_index_base100"] = 100 * d / m if d is not None and m is not None else None
        row["sources_with_data"] = ", ".join(k for k in keys if vals[k] is not None)
        row.update({
            "monetary_area": "Spain" if historical else "Euro area",
            "monetary_regime": "Spanish peseta" if historical else "Euro",
            "currency": "ESP" if historical else "EUR",
            "money_supply": raw[money_key],
            "money_supply_source": money_key,
            "money_supply_unit": "ESP, original currency units" if historical else "adjusted notional stock index",
            "real_gdp": raw[gdp_key],
            "real_gdp_source": gdp_key,
            "real_gdp_unit": "constant LCU (retrospective EUR)" if historical else "volume index, 2020=100",
            "m3_es_stock_months_available": counts.get("m3_stock_es", {}).get(year, 0),
            "m3_ea_index_months_available": counts.get("m3_index", {}).get(year, 0),
            "m3_ea_stock_months_available": counts.get("m3_stock", {}).get(year, 0),
            "annual_inflation_pct": annual_change(cost_factors[model], prior_cost_factor),
        })
        rows.append(row)
        # Advance even when data are missing so annual rates never span a gap.
        prior_amount = result
        prior_cost_factor = cost_factors[model]
        previous_values = raw
    return rows


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_results(path: Path, rows: list[dict], fmt: str, decimal_comma: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "json":
        write_json(path, rows)
        return
    def serialize(x):
        if x is None:
            return ""
        if isinstance(x, float):
            val = format(x, ".10g")  # Do not round during calculation.
            return val.replace(".", ",") if decimal_comma else val
        return x
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter=";")
        writer.writeheader()
        writer.writerows({k: serialize(v) for k, v in row.items()} for row in rows)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Estimate the remaining value of an original euro amount using M3/real GDP and compare it with price indices.",
        epilog="Amounts represent retained value in base-year euros (base amount divided by the cumulative cost factor). Monetary estimates are theoretical scenarios, not observed inflation. Incomplete years remain pending.")
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("--base-year", type=int, default=2008, help="Base year, 1975 or later (default: 2008).")
    p.add_argument("--end-year", type=int, default=CURRENT_YEAR, help="Last year included (default: current year).")
    p.add_argument("--base-amount", type=float, default=1000.0, help="Euro-denominated reference amount in the base year (hypothetical before 1999; default: 1000).")
    p.add_argument("--model", choices=MODELS, default="monetary",
                   help="Model for equivalent_amount_eur and annual_inflation_pct (year-over-year cost change). "
                        "Defaults to monetary. All available comparisons are also produced.")
    p.add_argument("--output", type=Path, help="Path to the CSV or JSON file. Default: target/depreciation.csv or target/depreciation.json next to this script.")
    p.add_argument("--format", choices=("csv", "json"), default="csv", help="Output format (default: semicolon-delimited CSV).")
    p.add_argument("--decimal-comma", action="store_true", help="Use decimal commas in CSV (useful for spreadsheet software with a decimal-comma locale).")
    p.add_argument("--cache-dir", type=Path, default=PROJECT_ROOT / "tmp" / "cache_depreciation", help="Directory for original responses and SHA-256 hashes (default: tmp/cache_depreciation next to this script).")
    p.add_argument("--offline", action="store_true", help="Use only cached responses for the same year range, without internet access.")
    p.add_argument("--timeout", type=float, default=60.0, help="Request timeout in seconds (default: %(default)g).")
    p.add_argument("--retries", type=int, default=1, help="Additional retries for transient failures (default: 1).")
    p.add_argument("--strict", action="store_true", help="Also fail if an applicable comparison source is unavailable or a past year is missing for the selected model. Older modern-only offline caches may omit optional CPI data.")
    return p


def main(argv: list[str] | None = None) -> int:
    p = parser()
    args = p.parse_args(argv)
    if not (FIRST_YEAR <= args.base_year <= args.end_year <= CURRENT_YEAR):
        p.error(f"Required: {FIRST_YEAR} <= base year <= end year <= {CURRENT_YEAR}.")
    if not math.isfinite(args.base_amount) or args.base_amount <= 0:
        p.error("Base amount must be positive and finite.")
    if not math.isfinite(args.timeout) or args.timeout <= 0 or not 0 <= args.retries <= 5:
        p.error("Timeout must be positive and retries must be between 0 and 5.")
    if args.decimal_comma and args.format != "csv":
        p.error("--decimal-comma is valid only with --format csv.")
    path = args.output or PROJECT_ROOT / "target" / f"depreciation.{args.format}"
    metadata_path = path.with_suffix(path.suffix + ".metadata.json")
    data: dict[str, dict[int, Observation]] = {}
    counts: dict[str, dict[int, int]] = {}
    receipts = []
    errors = []
    if args.model in ("hicp-es", "hicp-ea") and args.base_year < HICP_FIRST_YEAR:
        print(f"ERROR: {args.model} has no HICP base year before {HICP_FIRST_YEAR}; choose an available base year or the distinct cpi-es model.", file=sys.stderr)
        return 1
    requested_sources = sources(args.base_year, args.end_year)
    required = set(weights_for(args.model, args.base_year)) | set(weights_for(args.model, args.end_year))
    for source in requested_sources:
        print(f"Retrieving {source.key} ({source.provider})...", file=sys.stderr)
        try:
            payload, meta = get_cached(source, args.cache_dir, args.offline, args.timeout, args.retries)
            parsed = parse_source(payload, source)
            if source.monthly:
                data[source.key], counts[source.key] = annualize(parsed, args.base_year, args.end_year)
            else:
                data[source.key] = parsed
            receipts.append({"index": source.key, "description": source.name, "provider": source.provider,
                             **meta, "valid_years": sorted(data[source.key]),
                             "parser": source.parser or ("ecb" if source.monthly else "eurostat")})
        except (DataError, OSError, UnicodeError, json.JSONDecodeError) as exc:
            message = f"{source.key}: {exc}"
            print("WARNING: " + message, file=sys.stderr)
            errors.append(message)
            receipts.append({"index": source.key, "description": source.name, "provider": source.provider,
                             "url": source.url, "error": str(exc)})
            optional_legacy_cpi = False
            if (source.key == "cpi_es" and args.offline and args.base_year >= EURO_YEAR
                    and args.model != "cpi-es" and str(exc).startswith("No cached response")):
                cached, _ = cache_paths(source, args.cache_dir)
                fingerprint = hashlib.sha256(source.url.encode()).hexdigest()[:16]
                # Exempt an old snapshot with no CPI artifacts, not a broken CPI cache.
                optional_legacy_cpi = not any(args.cache_dir.glob(f"*_{fingerprint}{cached.suffix}*"))
            if source.key in required or (args.strict and not optional_legacy_cpi):
                print("ERROR: required source unavailable. No new table has been written.", file=sys.stderr)
                return 1
    try:
        rows = make_rows(data, counts, args.base_year, args.end_year, args.base_amount, args.model, CURRENT_YEAR)
        missing = [row["year"] for row in rows if row["year"] < CURRENT_YEAR and row["equivalent_amount_eur"] is None]
        if missing and args.strict:
            raise DataError(f"Complete historical years are missing for the selected model: {missing}")
        if missing:
            errors.append(f"Pending historical years for the selected model: {missing}")
        metadata = {"version": VERSION, "generated_utc": utc_now(), "model": args.model,
                    "base_year": args.base_year, "end_year": args.end_year, "base_amount": args.base_amount,
                    "logarithmic_weights": {s: -weights_for(args.model, args.base_year).get(s, 0) for s in sorted({x.key for x in requested_sources})},
                    "all_models": RETAINED_MODELS,
                    "cost_factor_models": MODELS,
                    "historical_retained_models": {m: {k: -e for k, e in w.items()} for m, w in HISTORICAL_MODELS.items()},
                    "historical_cost_factor_models": HISTORICAL_MODELS,
                    "logarithmic_weights_definition": "Base-regime retained-value weights; indices_used and the regime tables identify the specific annual-transition weights.",
                    "monetary_regimes": [
                        {"through_year": 1998, "area": "Spain", "currency": "ESP", "money_supply": "m3_stock_es",
                         "real_gdp": "real_gdp_es", "source_scope": "Historical national series"},
                        {"from_year": 1999, "area": "Euro area", "currency": "EUR", "money_supply": "m3_index",
                         "real_gdp": "real_gdp_ea", "source_scope": "Euro-area series, including same-series 1998 overlap for bridge"},
                    ],
                    "bridge_definition": "When the range crosses 1999, chain within-area annual transitions: national Spain through 1998, euro area from 1999 using euro-area 1998 observations. Household consumption stays Spain but changes source at the bridge, with Eurostat 1998 overlap. GDP-deflator-ea uses Spain before 1999. No ratios across unlike series.",
                    "missing_data_definition": "Within a single regime, valid endpoints permit a cumulative factor even if a year between is missing; annual changes across gaps are blank. Ranges crossing 1999 require every annual transition; a missing link leaves subsequent cumulative factors pending. Base model inputs must actually exist.",
                    "cpi_definition": "Spain national CPI is a separate contrast; HICP is not substituted with CPI. Older modern-only offline snapshots may lack CPI.",
                    "approx_velocity_definition": "Historical Spain nominal GDP in retrospective EUR divided by full-year mean M3 national stock converted at 166.386 ESP/EUR. Modern euro-area nominal GDP divided by M3 stock, both EUR millions. No estimate if either input is absent.",
                    "amount_definition": "Remaining value of the original nominal amount, in base-year euros: base_amount / cumulative cost factor. Before 1999 the euro-denominated reference amount is hypothetical, not a historical euro balance.",
                    "model_index_definition": "Retained-value index: 100 / cumulative cost factor.",
                    "annual_inflation_definition": (
                        "annual_inflation_pct = 100 * (F_t / F_(t-1) - 1), where F is the selected model's "
                        "cumulative cost factor. Unavailable in the base year or if either factor is missing. "
                        "Monetary estimates assume constant velocity. For gross-m3 this measures M3 growth."
                    ),
                    "change_definition": "Annual and cumulative changes in retained value; negative means depreciation. Value loss is 100 * (1 - equivalent_amount_eur / base_amount).",
                    "comparison_definition": "monetary_vs_hicp_difference_pct compares the two retained-value factors; raw source changes and the implied velocity diagnostic still use their original definitions.",
                    "frequency": "annual; average of 12 month-end M3 observations",
                    "monetary_assumption": "Constant velocity; proxy for monetary expansion per unit of real GDP, not observed inflation.",
                    "sources": receipts, "warnings": errors,
                    "pending_years": [r["year"] for r in rows if r["equivalent_amount_eur"] is None],
                    "rounding": "CSV: 10 significant digits; no intermediate rounding."}
        write_results(path, rows, args.format, args.decimal_comma)
        write_json(metadata_path, metadata)
    except (DataError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Table: {path} | {len(rows)} rows; pending: {metadata['pending_years']}")
    print(f"Metadata and sources: {metadata_path}")
    if errors:
        print("See metadata for warnings; fields without data remain blank.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
