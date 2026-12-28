# Euro monetary depreciation

A standalone Python CLI for estimating annual equivalent euro amounts since 2008. The default monetary scenario is adjusted euro-area M3 divided by real euro-area GDP, under a constant-velocity assumption. It estimates relative monetary expansion, **not measured consumer inflation**. The project also reports the Spanish and euro-area HICP, implicit GDP and consumption deflators, and gross M3 contrasts.

## Quick start

Extract the project archive, enter the `depreciacion_euro` directory and use Python 3.10 or later (no external packages are required).

```bash
python --version
python depreciacion.py --help
python depreciacion.py --version
```

Generate the annual table with original base amount EUR 1,000, from 2008 to 2026:

```bash
python depreciacion.py --anio-base 2008 --anio-fin 2026 --importe-base 1000 --decimal-coma
```

By default, the table is written to `target/depreciacion.csv` in the project directory; raw responses and their integrity metadata are stored in `tmp/cache_depreciacion/`. A companion `*.metadata.json` records sources, retrieval timestamps, hashes, weights, flags and unavailable years. The current CLI retains the previous Spanish argument names and CSV/JSON field names. The default locations have changed from the standalone package; explicitly supplied paths still work.

### Examples

```bash
# Choose Spanish HICP as the primary model (all other available contrasts remain).
python depreciacion.py --anio-fin 2026 --modelo ipca-es --salida target/ipca.csv

# Choose the implicit Spanish household consumption deflator.
python depreciacion.py --anio-fin 2026 --modelo deflactor-consumo --salida target/consumo.csv

# Export full precision JSON (no decimal-comma format needed).
python depreciacion.py --anio-fin 2026 --formato json --salida target/depreciacion.json

# Repeat from the original captured source responses, without network access.
python depreciacion.py --anio-fin 2026 --offline --cache-dir examples/reference/cache --salida target/reference.csv
```

The reference snapshot contains the eight authentic ECB/Eurostat series retrieved on 28 December 2026 by the preceding package. Its historical table contains 19 rows, with 2008–2025 populated and 2026 pending at capture (10 monthly M3 observations). This example is not a request for fresh data or an official publication of the estimated results. The snapshot and its metadata retain their original file contents and previous version references.

| Model (`--modelo`) | Definition |
| --- | --- |
| `monetario` (default) | Adjusted M3 / real GDP, each rebased to the base year. |
| `ipca-es` | Observed harmonised consumer price index in Spain. |
| `ipca-ea` | Observed harmonised consumer price index in the euro area. |
| `deflactor-consumo` | Implicit private consumption deflator in Spain. |
| `deflactor-pib-ea` | Implicit euro-area GDP deflator. |
| `m3-bruto` | Gross M3 expansion, without correction for real GDP. |

## How it works

The following informative diagram describes the existing flow; it does not add requirements. See [requirements](docs/REQUIREMENTS.md) and [architecture](docs/ARCHITECTURE.md).

```mermaid
flowchart TD
  A[ECB and Eurostat APIs] --> B[Raw response validation and integrity cache]
  C[Offline captured responses] --> B
  B --> D[Annual series and base-year normalisation]
  D --> E[Monetary model and independent price contrasts]
  E --> F[CSV or JSON and traceable metadata]
```

## Documentation and support

- [Methodology](docs/METHODOLOGY.md): source series, rationale, explicit exponents, formulas, limitations and data dictionary.
- [Requirements](docs/REQUIREMENTS.md), [architecture](docs/ARCHITECTURE.md), [decision index](docs/DECISIONS.md), [development guide](docs/DEVELOPMENT.md), [roadmap](docs/ROADMAP.md), [handoff](docs/HANDOUT.md) and [technical debt](docs/TECHNICAL_DEBT.md).
- [Changelog](docs/CHANGELOG.md) and [license](LICENSE). `VERSION` is the authoritative application version.

| Platform/runtime | Support status |
| --- | --- |
| Python 3.10+ standard library | Intended minimum; Python 3.12.16 on Linux verified for this candidate. |
| Linux | Verified in creation environment. |
| macOS / Windows | CLI aims to use portable Python APIs; not exercised here. Cleanup locking support may differ by platform; see development guide. |
| External network | Needed for refreshed data, not for offline reproduction. |

## Development and generated files

```bash
python -B -m unittest discover -s tests -v
```

`bin/`, `tmp/`, `target/`, virtual environments and bytecode are excluded from Git. The source archive omits these generated directories and contains the intentionally captured source evidence in `examples/reference/`. No installation is needed for the CLI or tests. No database or migrations are required (`+m0`).

Results can differ across models; the monetary estimate assumes constant velocity and should not be presented as the exact purchasing-power loss of a Spanish household. Incomplete annual source records yield blank values. The user can reproduce the immutable snapshot using the explicit offline command above even if the public API subsequently revises its series.
