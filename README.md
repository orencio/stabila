# Stabila

**One Stabila (STB, symbol S̅) represents the modelled value of one euro in 2000.** Stabila is an annual unit of account for comparing prices, wages and savings across years. In 2000, EUR 1,000 equals exactly 1,000 STB. In the 2025 example below, the same nominal EUR 1,000 represents 390.25 STB.

The project uses the growth of broad money (M3) relative to real GDP, assuming constant money velocity. It uses Spanish data through 1998 and euro-area data from 1999. Stability means constant value **under this monetary model**. Individual prices and the purchasing power of a particular household can follow different paths.

## Use the web calculator

[Stabila](html/index.html) lets you compare two years in the browser. Edit **any** of the three amounts. Changing either year keeps the last amount you edited fixed and recalculates the other two. Swap years to reverse the comparison, or reset to EUR 1,000 in 2000 and the latest available year.

| EUR in 2008 | STB | EUR in 2020 |
| ---: | ---: | ---: |
| 1,000.00 | 627.03 | 1,494.09 |

The chart tracks the euro value of one STB from the first year to the second. Its percentage describes the change in that quote. The calculator uses unrounded ratios to update amounts and displays two decimal places. It uses Spanish for Spanish browser locales and English otherwise.

Open **How it works** and select **Learn more about the calculation on GitHub** above **Got it**. The link opens the [Stabila repository](https://github.com/orencio/stabila) in a new tab, leaving your calculation open. The help text and link follow the interface language. Visiting GitHub requires an internet connection.

### Run locally

Place the annual CSV in `data/depreciation.csv` or [generate it](#prepare-a-stabila-input-file). From the repository root, start the Python 3.10+ preview server.

```bash
python -B util/serve_web.py
```

Open [Stabila on this computer](http://127.0.0.1:8000/html/). Stop the preview with Ctrl+C. Opening the HTML directly as a file bypasses the HTTP server needed to retrieve the CSV.

### Use on a phone

The calculator lives in `html/`. Keep the operator's `data/` directory alongside it. Both directories must be served from the same origin. Only the CSV is needed from `data/`.

| Path relative to the project root | Purpose |
| --- | --- |
| `html/index.html` | Responsive calculator with inline CSS, calculation logic, SVG graphics and favicon |
| `html/manifest.webmanifest` | App name, installation icons, start URL and scope |
| `html/sw.js` | Network-first page and installation asset cache scoped to `html/` |
| `html/icon-192.png`, `html/icon-512.png` | Home screen icons displaying S̅, an S with an overline |
| `data/depreciation.csv` | Annual data maintained independently of the web assets |

Run `python -B util/build_zip.py --web` to create `target/dist/stabila-pwa-<version>.zip`, where `<version>` is the full value in [VERSION](VERSION). Extract it at the project root of the static site. It already contains the `html/` directory. Supply the CSV separately at `data/depreciation.csv`. The archive builder refuses to overwrite an existing file.

Open the HTTPS site in the phone browser and use its install or home screen action where supported. The loopback preview above is accessible only on the computer running it. The web app requires no Python runtime on the host. Anyone with access to the site can download the CSV. The browser only needs the CSV and the five assets in `html/`.

### GitHub Pages paths

With [branch publishing](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) from `main` and `/ (root)`, the project would use the following URLs.

| Resource | URL |
| --- | --- |
| Calculator | `https://orencio.github.io/stabila/html/` |
| Annual data | `https://orencio.github.io/stabila/data/depreciation.csv` |

These paths assume the repository layout is preserved. The calculator entry point is `html/index.html`. Use the trailing slash on the directory URL. The local preview redirects its root to `/html/`. That redirect belongs to the Python preview server and does not apply to GitHub Pages.

The page resolves `../data/depreciation.csv` from `/stabila/html/`, keeping the repository prefix. The manifest, worker and icons resolve within the page directory. See [DEC-009](docs/decisions/DEC-009/DEC-009.md) for the layout decision.

The repository tracks the operator's CSV and its companion metadata. Publishing the branch root can also expose the metadata, including local cache paths. Review these paths before publishing a new snapshot. A dedicated Pages artifact can limit the site to `html/` and the public CSV.

### Refresh the data

Replace `data/depreciation.csv` when you have a new calculation. The page fetches `../data/depreciation.csv` when it opens, when connectivity returns or when you select **Refresh**. No rebuild is needed. The file must contain `year` and `monetary_index_base100` with a positive index for 2000. Blank indices remain unavailable, even if a different model has data.

First use requires connectivity. If a download fails or a file is invalid, the page identifies the last valid copy and its local save date when available. That date records the download, not the publication date of the observations. Reopening while disconnected depends on the browser retaining the application cache and data. Entered amounts stay in the page and are discarded on reload.

For the formulas and a standalone Python example see [Calculate STB from the CSV](#calculate-stb-from-the-csv). The [separate Python converter](docs/ARCHITECTURE.md#stabila-workflow) and change to the CLI's default output location remain planned.

## Annual Stabila values

Read each row in two directions. The third column holds the euro amount fixed. The last column holds the Stabila amount fixed.

| Year | EUR per 1 STB | STB for EUR 1,000 | EUR for 1,000 STB |
| ---: | ---: | ---: | ---: |
| 1975 | 0.110927 | 9,014.96 | 110.93 |
| 1999 | 0.991076 | 1,009.00 | 991.08 |
| **2000** | **1.000000** | **1,000.00** | **1,000.00** |
| 2008 | 1.594813 | 627.03 | 1,594.81 |
| 2010 | 1.690258 | 591.63 | 1,690.26 |
| 2015 | 1.850246 | 540.47 | 1,850.25 |
| 2020 | 2.382787 | 419.68 | 2,382.79 |
| 2024 | 2.509901 | 398.42 | 2,509.90 |
| 2025 | 2.562461 | 390.25 | 2,562.46 |
| 2026 | Pending | Pending | Pending |

These selected years come from the [30 December 2026 calculation](docs/DEVELOPMENT.md#operator-snapshot-verification). The 1975 row uses retrospective euro equivalents at 166.386 pesetas per euro. The 2026 estimate is pending because M3 data are available only from January through November. A later download may revise the figures. Quotes are displayed to six decimal places and amounts to two. Each amount uses the full index values in the CSV.

From 2024 to 2025, the euro cost of one STB rose by **2.09%**. An item priced at EUR 1,000 in 2024 would cost EUR 1,020.94 in 2025 at the same modelled value of 398.42 STB. The [annual inflation field](#how-to-read-annual-inflation) reports this rate under the monetary model.

### Did a product become more expensive?

Consider a product priced at EUR 100 in 2000. Its reference value was 100 STB.

| Price in 2025 | Value in 2025 | Change since 2000 in STB |
| ---: | ---: | ---: |
| EUR 200.00 | 78.05 STB | −21.95% |
| EUR 256.25 | 100.00 STB | Approximately zero |
| EUR 300.00 | 117.07 STB | +17.07% |

At EUR 200 the nominal price doubled, yet the product cost fewer STB. The middle row illustrates a price that kept pace with monetary depreciation to the displayed precision. To compare any two years, convert each price using its own year before calculating the percentage change.

The choice of measure matters. In the same data, the Spanish national CPI gives a 2025 cost of about EUR 1.78 for the consumption represented by EUR 1 in 2000. The monetary model gives EUR 2.56 per STB. The project keeps CPI, HICP, deflators and gross M3 as [separate comparisons](#models). See [why the monetary model defines STB](docs/decisions/DEC-006/DEC-006.md).

### Calculate STB from the CSV

Let `I_t` be the `monetary_index_base100` value for year `t`. Read **both years from one file**. The index measures value retained, so a lower index means more euros are needed to equal one STB. The column `model_index_base100` depends on the selected CLI model and may describe a different measure.

| Question | Calculation |
| --- | --- |
| How many euros equal one STB in year t? | `Q_t = I_2000 / I_t` |
| How many STB does an amount in euros represent? | `STB = EUR / Q_t` |
| How many euros represent a given STB amount? | `EUR = STB × Q_t` |

For 2025 the quote is `11.09267076 / 4.328912334 ≈ 2.562461` EUR per STB. For 2000 the two indices are identical, so the quote is exactly one. The CSV's base year sets the index scale. The year 2000 fixes the meaning of STB. See the [derivation and availability rules](docs/METHODOLOGY.md#stabila-conversion).

If you already have `data/depreciation.csv`, this Python example reads it locally without downloading or writing anything. Set `year` to the desired year.

```python
import csv
from decimal import Decimal

year = 2025
indices = {}
with open("data/depreciation.csv", encoding="utf-8-sig", newline="") as source:
    for row in csv.DictReader(source, delimiter=";"):
        key = int(row["year"])
        if key in indices:
            raise ValueError(f"Duplicate year {key}")
        value = row["monetary_index_base100"].strip().replace(",", ".")
        indices[key] = Decimal(value) if value else None

for key in (2000, year):
    index = indices.get(key)
    if index is None or not index.is_finite() or index <= 0:
        raise ValueError(f"No usable monetary index for {key}")

quote = indices[2000] / indices[year]
print(f"EUR 1,000 in {year} = {1000 / quote:,.2f} STB")
print(f"1,000 STB in {year} = EUR {1000 * quote:,.2f}")
```

## Requirements

- Python 3.10 or later (standard library only; no external packages to install).
- Internet access for the ECB, Eurostat, World Bank and historical IMF data via FRED, or matching cached responses for offline use.
- Run `depreciation.py` from the Git checkout or an extracted source archive. Keep the `lib/` package, including `lib/historical_sources.py`, alongside the entry point; the historical source helpers are imported automatically, not executed separately. The CLI reads its version from [VERSION](VERSION). No database migrations are required.

## Quick start

From the project directory:

```bash
python --version
python depreciation.py --help
python depreciation.py --version
```

### Prepare a Stabila input file

Skip this step if you already have the desired data. The command below **replaces the CSV and its companion metadata** at the specified destination. Use a fresh path with `--output` to keep an earlier snapshot.

```bash
python depreciation.py --base-year 1975 --end-year 2026 --model monetary --output data/depreciation.csv
```

Keep `data/depreciation.csv.metadata.json` with the CSV to trace the source queries, dates, version and warnings. Review the monetary index for each required year. A blank index means the quote is unavailable. Neither bundled example includes 2000.

### Run the depreciation CLI

The default base is EUR 1,000 in 2008. For STB conversions, choose a range covering **both 2000 and the valuation year**. For example, the following command writes the full 1975–2026 estimate using decimal commas to the current default location.

```bash
python depreciation.py --base-year 1975 --end-year 2026 --base-amount 1000 --decimal-comma
```

For dates before 1999, the amount is expressed in a retrospective euro-equivalent unit using the irrevocable conversion rate of 166.386 pesetas (ESP) per EUR; EUR 1,000 represents ESP 166,386. This is a fixed presentation convention, not a contemporaneous exchange rate or a claim that euros existed in Spain in 1975.

The default output is `target/depreciation.csv` relative to the project script. Source responses and integrity metadata are stored in `tmp/cache_depreciation/`. A companion `target/depreciation.csv.metadata.json` records sources, capture timestamps, hashes, model weights, regimes, flags and unavailable years. The directories are created automatically when needed.

### How to interpret an amount

For a cumulative cost factor F relative to the chosen base year, the result is `base_amount / F`, expressed in base-year euros. This is the estimated remaining value of an unchanged nominal amount, not the current amount required to preserve purchasing power.

For complete data crossing the monetary transition, the program chains Spanish annual growth through 1998 with euro-area growth from the 1998-to-1999 comparison onward. It does not divide country-level monetary stocks by euro-area levels. A missing annual link leaves subsequent cross-regime results pending. In a wholly historical or wholly euro-era range, a later valid observation can still be compared directly to its base, but annual changes across missing years remain blank. No missing observations are interpolated.

### How to read annual inflation

Read `annual_inflation_pct` for the percentage change in cost since the previous year under the selected `--model`. For example, if the same purchase rises from EUR 100 to EUR 125, inflation is **+25%**. The original EUR 100 now buys 80% as much, so `annual_change_pct` is **−20%**.

With the default `monetary` model, the estimate equals the percentage change in EUR per STB when both annual quotes are available. For observed Spanish consumer price changes, read `cpi_es_change_pct`. Selecting `gross-m3` reports M3 growth without adjusting for real output.

## Command-line options

| Option | Description | Default |
| --- | --- | --- |
| `-h`, `--help` | Display usage, options and descriptions, then exit. | — |
| `--version` | Display the application version and exit. | — |
| `--base-year YEAR` | Initial reference year, at least 1975. | `2008` |
| `--end-year YEAR` | Inclusive final year, between base year and current year. | Current year |
| `--base-amount EUR` | Positive, finite nominal amount expressed in euros in the base year. | `1000.0` |
| `--model MODEL` | Primary model for `equivalent_amount_eur`, `annual_change_pct` and `annual_inflation_pct`. Other available comparisons are also included. | `monetary` |
| `--output PATH` | Output file path. Relative paths supplied explicitly are relative to the working directory. | `target/depreciation.csv` or `target/depreciation.json`, next to the script |
| `--format {csv,json}` | Choose semicolon-delimited CSV or JSON output. | `csv` |
| `--decimal-comma` | Use a comma as the decimal separator in CSV. Not valid for JSON. | Disabled |
| `--cache-dir PATH` | Directory containing raw responses and their SHA-256 metadata; explicit relative paths refer to the working directory. | `tmp/cache_depreciation/`, next to the script |
| `--offline` | Read only existing cached responses for the exact source queries; do not make network requests. | Disabled |
| `--timeout SECONDS` | Positive timeout in seconds for each request attempt. | `60.0` |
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
| `annual_inflation_pct` | Percentage change in the selected model's cost from the immediately preceding year. |
| `cumulative_change_pct` | Change in retained value from the base year. |
| `model_value_loss_pct` | Model-implied percentage loss: `100 × (1 − retained_amount/base_amount)`. |
| `model_index_base100` | Retained-value index with base year 100. |
| `monetary_area`, `monetary_regime`, `currency` | Current year's monetary geography, historical regime and currency. |
| `model`, `indices_used`, `data_status`, `model_flags` | Selected model, applicable retained-value exponents, availability and source flags. |
| `*_amount_eur` and corresponding `*_index_base100` | Retained-value estimate and index for each independent model. |

The full [results dictionary](docs/METHODOLOGY.md) documents source columns, monthly coverage and velocity diagnostics. CSV uses UTF-8 with a byte-order mark and semicolons, serialising floats to ten significant digits. JSON uses floating-point precision. Both annual rates are blank in CSV and `null` in JSON for the base year or when either year's model estimate is unavailable. The calculation never skips a missing year.

The complete pre-extension reference snapshot and Spanish source methodology are retained as historical evidence. The 1999+ source definitions and retained-value formulas remain those of the previous standalone English script; the new historical regime, distinct CPI comparison and extra provenance fields extend its table schema. The old Spanish CLI names and required-current-amount outputs are not the current interface.

The application has no persistent database. `bin/`, `tmp/` and `target/` are local/generated directories and excluded from the source archive. See [DEVELOPMENT.md](docs/DEVELOPMENT.md) for actual checks and supported toolchain, and [REQUIREMENTS.md](docs/REQUIREMENTS.md) for approved scope.

A [live check on 28 December 2026](docs/DEVELOPMENT.md#ecb-bridge-verification) confirmed all twelve monthly observations for both ECB M3 series in 1998 and 1999. The 1975–2026 run produced complete monetary estimates through 2025. Only ten months of M3 were available for 2026 at the time.
