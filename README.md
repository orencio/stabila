# Euro and peseta monetary depreciation

A Python CLI estimating how much economic value an unchanged nominal amount retains each year, for inclusive annual ranges from 1975 to the current year. Its default base is EUR 1,000 in 2008.

The default monetary scenario uses growth of broad money (M3) relative to real GDP, assuming constant money velocity: Spain through 1998, then the euro area from 1999. It is a theoretical estimate of monetary depreciation, **not measured consumer inflation**. Separate comparisons use a Spanish national CPI, harmonised consumer price indices (HICP), national-accounts deflators and uncorrected growth in the monetary measure.

## Requirements

- Python 3.10 or later (standard library only; no external packages to install).
- Internet access for the ECB, Eurostat, World Bank and historical IMF data via FRED, or matching cached responses for offline use.
- Extract the complete project and run the entry point `depreciation.py`. Keep the `lib/` package, including `lib/historical_sources.py`, alongside the entry point; the historical source helpers are imported automatically, not executed separately. The user-specified application version is `0.2.0+m0`, defined in [VERSION](VERSION); no database migrations are required.

## Quick start

From the project directory:

```bash
python --version
python depreciation.py --help
python depreciation.py --version
```

Generate a monetary estimate of the value retained by EUR 1,000 from 1975 through 2026:

```bash
python depreciation.py --base-year 1975 --end-year 2026 --base-amount 1000 --decimal-comma
```

For dates before 1999, the amount is expressed in a retrospective euro-equivalent unit using the irrevocable conversion rate of 166.386 pesetas (ESP) per EUR; EUR 1,000 represents ESP 166,386. This is a fixed presentation convention, not a contemporaneous exchange rate or a claim that euros existed in Spain in 1975.

The default output is `target/depreciation.csv` relative to the project script. Source responses and integrity metadata are stored in `tmp/cache_depreciation/`. A companion `target/depreciation.csv.metadata.json` records sources, capture timestamps, hashes, model weights, regimes, flags and unavailable years. The directories are created automatically when needed.

### How to interpret an amount

For a cumulative cost factor F relative to the chosen base year, the result is `base_amount / F`, expressed in base-year euros. This is the estimated remaining value of an unchanged nominal amount, not the current amount required to preserve purchasing power.

For complete data crossing the monetary transition, the program chains Spanish annual growth through 1998 with euro-area growth from the 1998-to-1999 comparison onward. It does not divide country-level monetary stocks by euro-area levels. A missing annual link leaves subsequent cross-regime results pending. In a wholly historical or wholly euro-era range, a later valid observation can still be compared directly to its base, but annual changes across missing years remain blank. No missing observations are interpolated.

## Command-line options

| Option | Description | Default |
| --- | --- | --- |
| `-h`, `--help` | Display usage, options and descriptions, then exit. | — |
| `--version` | Display the application version and exit. | — |
| `--base-year YEAR` | Initial reference year, at least 1975. | `2008` |
| `--end-year YEAR` | Inclusive final year, between base year and current year. | Current year |
| `--base-amount EUR` | Positive, finite nominal amount expressed in euros in the base year. | `1000.0` |
| `--model MODEL` | Primary model for the `equivalent_amount_eur` column. Other available models are also included. | `monetary` |
| `--output PATH` | Output file path. Relative paths supplied explicitly are relative to the working directory. | `target/depreciation.csv` or `target/depreciation.json`, next to the script |
| `--format {csv,json}` | Choose semicolon-delimited CSV or JSON output. | `csv` |
| `--decimal-comma` | Use a comma as the decimal separator in CSV. Not valid for JSON. | Disabled |
| `--cache-dir PATH` | Directory containing raw responses and their SHA-256 metadata; explicit relative paths refer to the working directory. | `tmp/cache_depreciation/`, next to the script |
| `--offline` | Read only existing cached responses for the exact source queries; do not make network requests. | Disabled |
| `--timeout SECONDS` | Positive per-request timeout in seconds. | `25.0` |
| `--retries N` | Additional retries for transient network failures, from 0 to 5. | `1` |
| `--strict` | Fail for unavailable applicable comparison sources or incomplete historical years in the selected model; see the legacy-cache note below. | Disabled |

## Models

The weights shown below are logarithmic exponents of the annual **cost** factor. The corresponding retained-value factors use the inverse signs. Sources not listed for a model have exponent zero. These models are presented independently, not combined using arbitrary weights.

| Model (`--model`) | Through 1998 | From 1999 |
| --- | --- | --- |
| `monetary` | Spanish M3 stock (+1) / growth correction from Spanish real GDP (−1) | Adjusted euro-area M3 index (+1), real euro-area GDP (−1) |
| `gross-m3` | Spanish M3 stock (+1) | Adjusted euro-area M3 index (+1) |
| `gdp-deflator-ea` | Spanish nominal GDP (+1), real GDP (−1), historical predecessor | Euro-area nominal GDP (+1), real GDP (−1) |
| `consumption-deflator` | Spanish nominal consumption (+1), real consumption (−1), WDI | Same geography and exponents, Eurostat |
| `cpi-es` | Spanish national CPI (+1) | Spanish national CPI (+1) |
| `hicp-es` | Spanish HICP (+1) only if observations are available | Spanish HICP (+1) |
| `hicp-ea` | Euro-area HICP (+1) only if observations are available | Euro-area HICP (+1) |

The HICP models require the corresponding genuine HICP data for the comparison; they are not backfilled with the Spanish national CPI. The CLI rejects base years before 1996 for selected HICP models; actual source values are still required. A pre-HICP base year cannot be used to calculate HICP retained value across an unobserved earlier period.

### Examples

```bash
# Spain-only historical interval.
python depreciation.py --base-year 1975 --end-year 1998

# Historical price comparison on the Spanish national CPI.
python depreciation.py --base-year 1975 --end-year 2026 --model cpi-es

# Euro-era Spanish HICP.
python depreciation.py --base-year 2008 --end-year 2026 --model hicp-es

# Choose the implicit Spanish household consumption deflator.
python depreciation.py --base-year 1975 --end-year 2026 --model consumption-deflator --output target/consumption.csv

# Export JSON.
python depreciation.py --base-year 1975 --end-year 2026 --format json --output target/depreciation.json

# Replay the retained modern source snapshot offline.
python depreciation.py --base-year 2008 --end-year 2026 --offline --cache-dir examples/reference/cache --output target/reference.csv
```

The new [historical reference capture](examples/historical_reference/README.md) contains genuine 1975–1998 responses. Replay that complete range without a network:

```bash
python depreciation.py --base-year 1975 --end-year 1998 --offline --strict --cache-dir examples/historical_reference/cache --output target/historical-replay.csv
```

The included [reference snapshot](examples/reference/README.md) contains eight original ECB/Eurostat series captured on 28 December 2026, with 18 complete years (2008–2025) and a pending 2026 row (ten monthly M3 observations). This example preserves the old raw responses and receipts; it cannot provide the new historical Spanish inputs or national CPI. For an offline replay with this cache, Spanish CPI is unavailable and is an optional additional comparison unless selected as the primary model. The original captured CSV used the old purchasing-power-preserving current-amount formula: its output amounts must not be byte-compared with the new retained-value results as if they were the same metric.

## Data sources and availability

| Data | Through 1998 | From 1999 |
| --- | --- | --- |
| Broad money | IMF historical Spanish M3 stock via FRED, `MYAGM3ESM189N` | ECB adjusted M3 index, BSI |
| Real GDP | World Bank WDI, `NY.GDP.MKTP.KN` | Eurostat, `nama_10_gdp`, euro area |
| Nominal GDP | WDI, `NY.GDP.MKTP.CN` | Eurostat, `nama_10_gdp`, euro area |
| Nominal/real Spanish consumption | WDI, `NE.CON.PRVT.CN` / `NE.CON.PRVT.KN` | Eurostat, `nama_10_gdp`, Spain |
| Spanish national CPI | WDI, `FP.CPI.TOTL` | WDI, `FP.CPI.TOTL` |
| Spanish/euro-area HICP | Eurostat where available | Eurostat, `prc_hicp_ainr` |
| M3 stock for approximate velocity | Historical M3 stock (ESP), converted to EUR for comparison to WDI nominal GDP | ECB BSI, monthly outstanding stock in EUR millions |

Provider access:

- [ECB Data Portal](https://data.ecb.europa.eu/) and [Eurostat Data Browser](https://ec.europa.eu/eurostat/databrowser/) for the eight retained modern series.
- [IMF M3 Spain via FRED](https://fred.stlouisfed.org/series/MYAGM3ESM189N) and [World Bank indicators](https://data.worldbank.org/) for historical Spanish series.
- See [methodology](docs/METHODOLOGY.md) for all identifiers, exact datasets, filters, query contracts, limitations and provenance.

Monthly monetary observations are averaged only when all twelve valid months are present. Annual observations are used directly. Incomplete years yield blank values or JSON `null` for the affected calculations. Explicit comparisons can be unavailable even when the primary model is available. All published data remain subject to revision.

## Output and compatibility

The principal fields are:

| Column | Meaning |
| --- | --- |
| `year` | Calendar year. |
| `equivalent_amount_eur` | Estimated retained value of the unchanged nominal amount, in base-year euros. |
| `annual_change_pct` | Change in retained value from the immediately preceding year. |
| `cumulative_change_pct` | Change in retained value from the base year. |
| `model_value_loss_pct` | Model-implied percentage loss: `100 × (1 − retained_amount/base_amount)`. |
| `model_index_base100` | Retained-value index with base year 100. |
| `monetary_area`, `monetary_regime`, `currency` | Current year's monetary geography, historical regime and currency. |
| `model`, `indices_used`, `data_status`, `model_flags` | Selected model, applicable retained-value exponents, availability and source flags. |
| `*_amount_eur` and corresponding `*_index_base100` | Retained-value estimate and index for each independent model. |

The full [results dictionary](docs/METHODOLOGY.md) documents source columns, monthly coverage and velocity diagnostics. CSV uses UTF-8 with a byte-order mark and semicolons, serialising floats to ten significant digits. JSON uses floating-point precision. Missing years are not skipped when calculating annual change.

The complete pre-extension reference snapshot and Spanish source methodology are retained as historical evidence. The 1999+ source definitions and retained-value formulas remain those of the previous standalone English script; the new historical regime, distinct CPI comparison and extra provenance fields extend its table schema. The old Spanish CLI names and required-current-amount outputs are not the current interface.

The application has no persistent database. `bin/`, `tmp/` and `target/` are local/generated directories and excluded from the source archive. See [DEVELOPMENT.md](docs/DEVELOPMENT.md) for actual checks and supported toolchain, and [REQUIREMENTS.md](docs/REQUIREMENTS.md) for approved scope.

**Verification of this candidate:** all 51 automated tests passed; the live 1975–1998 CLI produced 24 complete monetary-model rows. The earlier modern cache replay also passed. All six Eurostat 1998–1999 bridge queries returned both annual observations, but the ECB M3 index and stock bridge requests timed out repeatedly. Consequently, a full live mixed-regime run is not certified; the bridge is tested with synthetic observations. Internet access to the ECB series is needed for such a run, and the programme will not substitute or invent missing data.
