# Euro monetary depreciation

A standalone Python command-line tool that estimates the annual equivalent of a base amount in euros, starting in 2008 by default. It compares monetary expansion with published consumer price indices and implicit deflators for Spain and the euro area.

The default monetary scenario is adjusted euro-area M3 divided by real euro-area GDP, under a constant-velocity assumption. It estimates monetary expansion per unit of real output, **not measured consumer inflation** or the exact purchasing-power loss of an individual household.

## Requirements

- Python 3.10 or later (standard library only; no external packages to install).
- Internet access for fresh ECB and Eurostat data, or matching cached responses for offline use.
- `euro_depreciation.py` is self-contained; no separate version file is required. Its standalone English interface is version `2.0.0+m0` (no database migrations).

## Quick start

Place `euro_depreciation.py` in a directory of your choice and open a terminal there.

```bash
python --version
python euro_depreciation.py --help
python euro_depreciation.py --version
```

Generate the annual table for EUR 1,000 in 2008 through 2026:

```bash
python euro_depreciation.py --base-year 2008 --end-year 2026 --base-amount 1000 --decimal-comma
```

The default output is `target/depreciation.csv`, relative to the script directory. Original source responses and integrity metadata are stored in `tmp/cache_depreciation/`. A companion `target/depreciation.csv.metadata.json` records sources, download timestamps, hashes, model weights, flags and unavailable years. The directories are created automatically when needed.

## Command-line options

| Option | Description | Default |
| --- | --- | --- |
| `-h`, `--help` | Display usage, options and descriptions, then exit. | — |
| `--version` | Display the script version and exit. | — |
| `--base-year YEAR` | Initial reference year. Must be at least 1999. | `2008` |
| `--end-year YEAR` | Last year included. Must be between the base year and the current year. | Current year |
| `--base-amount EUR` | Positive, finite amount in euros in the base year. | `1000.0` |
| `--model MODEL` | Primary model for the `equivalent_amount_eur` column. Other available models are also included. | `monetary` |
| `--output PATH` | Output file path. Relative paths supplied explicitly are relative to the working directory. | `target/depreciation.csv` or `target/depreciation.json`, next to the script |
| `--format {csv,json}` | Choose semicolon-delimited CSV or JSON output. | `csv` |
| `--decimal-comma` | Use a comma as the decimal separator in CSV. Not valid for JSON. | Disabled |
| `--cache-dir PATH` | Directory containing raw responses and their SHA-256 metadata. Explicit relative paths are relative to the working directory. | `tmp/cache_depreciation/`, next to the script |
| `--offline` | Read only existing cached responses for the exact year range; do not make network requests. | Disabled |
| `--timeout SECONDS` | Positive per-request timeout in seconds. | `25.0` |
| `--retries N` | Number of additional retries for transient network failures, from 0 to 5. | `1` |
| `--strict` | Fail if a comparison source is unavailable or a complete historical year is missing for the selected model. | Disabled |

## Models

For each source series \(X\), define its base-year-normalised factor as \(X_t / X_b\). The model factor is the product of those ratios raised to the specified exponents. The equivalent amount is the base amount multiplied by the model factor. Source weights are logarithmic exponents, not percentages of a combined basket. All sources not listed for a particular model have exponent zero for that model.

| Model (`--model`) | Source series and exponents | Interpretation |
| --- | --- | --- |
| `monetary` (default) | `m3_index` (+1), `real_gdp_ea` (−1) | Adjusted M3 expansion per unit of real euro-area output, assuming constant velocity. |
| `hicp-es` | `hicp_es` (+1) | Published Spanish Harmonised Index of Consumer Prices (HICP). |
| `hicp-ea` | `hicp_ea` (+1) | Published euro-area HICP. |
| `consumption-deflator` | `nominal_consumption_es` (+1), `real_consumption_es` (−1) | Implicit Spanish household and non-profit institutions serving households (NPISH) consumption deflator. |
| `gdp-deflator-ea` | `nominal_gdp_ea` (+1), `real_gdp_ea` (−1) | Implicit euro-area GDP deflator. |
| `gross-m3` | `m3_index` (+1) | Gross adjusted M3 expansion without real GDP adjustment. |

### Examples

```bash
# Choose Spanish HICP as the primary model.
python euro_depreciation.py --end-year 2026 --model hicp-es --output target/hicp-es.csv

# Choose the implicit Spanish household consumption deflator.
python euro_depreciation.py --end-year 2026 --model consumption-deflator --output target/consumption.csv

# Export full-precision JSON.
python euro_depreciation.py --end-year 2026 --format json --output target/depreciation.json

# Use strict validation for a completed historical period.
python euro_depreciation.py --base-year 2008 --end-year 2025 --strict

# Repeat from previously captured source responses, without network access.
python euro_depreciation.py --base-year 2008 --end-year 2026 --offline --cache-dir examples/reference/cache --output target/reference.csv
```

The offline example requires the reference cache from the earlier project archive. If you have it, use its actual directory path. The earlier capture contains eight ECB/Eurostat series retrieved on 28 December 2026. Its 19 annual rows cover 2008–2026; 2026 was pending at capture (10 monthly M3 observations). This is historical reference data, not a guarantee of current data availability. The English script can read the original cache by matching the source URL fingerprint and verifying the URL and SHA-256; it does not rewrite it in offline mode.

## Data sources

| Source key | Provider | Data |
| --- | --- | --- |
| `m3_index` | European Central Bank (ECB), BSI | Adjusted index of euro-area M3 notional stocks; monthly. |
| `real_gdp_ea` | Eurostat, `nama_10_gdp` | Euro-area real GDP (chain-linked volume index). |
| `m3_stock` | ECB, BSI | Month-end euro-area M3 stock, EUR millions; monthly. |
| `nominal_gdp_ea` | Eurostat, `nama_10_gdp` | Euro-area nominal GDP, EUR millions. |
| `hicp_es` | Eurostat, `prc_hicp_ainr` | Spanish all-items annual-average HICP. |
| `hicp_ea` | Eurostat, `prc_hicp_ainr` | Euro-area all-items annual-average HICP. |
| `nominal_consumption_es` | Eurostat, `nama_10_gdp` | Spanish household and NPISH final consumption at current prices, EUR millions. |
| `real_consumption_es` | Eurostat, `nama_10_gdp` | Corresponding chain-linked real consumption index. |

Official data endpoints:

- [ECB Data Portal](https://data.ecb.europa.eu/) — `https://data-api.ecb.europa.eu/service/data/BSI/`
- [Eurostat Data Browser](https://ec.europa.eu/eurostat/databrowser/) — `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/`

The metadata file contains the exact URL for each series, including its dataset filters, year range and data format. ECB monthly observations are averaged only when all twelve months are available. Eurostat annual observations are used directly. Incomplete years yield blank CSV values or JSON `null`; published observations remain subject to revision.

## Output columns

| Column | Meaning |
| --- | --- |
| `year` | Calendar year. |
| `equivalent_amount_eur` | Base amount adjusted by the selected model. |
| `annual_change_pct` | Change in the equivalent amount from the immediately preceding year. |
| `cumulative_change_pct` | Change in the equivalent amount from the base year. |
| `model_value_loss_pct` | Loss of model-implied value of the original nominal amount, measured as `100 × (1 − base_amount / equivalent_amount_eur)`. |
| `model_index_base100` | Selected model's cumulative index, with base year 100. |
| `model`, `indices_used` | Primary model and source exponents. |
| `data_status`, `model_flags` | Data availability/revision status and source flags. |
| `m3_months_available`, `m3_stock_months_available` | Monthly observations available for the respective M3 series. |
| Each source key, its `_change_pct` and `_flag` | Source value, year-on-year change, and source observation flag. |
| `monetary_amount_eur`, `hicp_es_amount_eur`, `hicp_ea_amount_eur`, `consumption_deflator_es_amount_eur`, `gdp_deflator_ea_amount_eur`, `gross_m3_amount_eur` | Equivalent amount calculated independently for each model. |
| `<model>_index_base100` | Associated base-100 model indices (`monetary`, `hicp_es`, `hicp_ea`, `consumption_deflator_es`, `gdp_deflator_ea`, `gross_m3`). |
| `monetary_vs_hicp_difference_pct` | Percentage difference between monetary and Spanish HICP factors. |
| `approx_m3_velocity` | Approximate annual turnover, nominal euro-area GDP divided by annual-average M3 stock. |
| `implied_velocity_index_base100` | Implied velocity factor derived from the GDP deflator and monetary model; diagnostic only. |
| `sources_with_data` | Source keys available for that year. |

CSV output uses UTF-8 with a byte-order mark and a semicolon separator, rounding numeric strings to 10 significant digits. JSON retains floating-point precision. Calculations do not use intermediate rounding. Missing years are not skipped when calculating annual change.

## Compatibility with the previous project

The standalone English edition translates CLI arguments, model names, source identifiers, output columns, metadata fields and messages. The calculation methodology and upstream data-series identifiers are unchanged. Existing CSV/JSON consumers and commands written for the Spanish interface must use the new names. The old cached raw responses remain readable for the same query year range; newly downloaded responses use English filenames and metadata keys.

The previous archive's `docs/METHODOLOGY.md` remains a reference for the methodology, and its `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT.md`, `docs/DECISIONS.md` and `LICENSE` document the original project. Those files retain the previous interface and version references; use this README for the English script's command-line usage. The previous archive is not modified by these two standalone files.

`bin/`, `tmp/` and `target/` are local/generated directories and should remain excluded from Git. No database or migration is required. The English script has been checked on Linux with Python 3.12 using the previous offline snapshot; refreshed network retrieval and other platforms were not re-tested for this translation.
