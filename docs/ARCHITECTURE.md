# Architecture

## Scope and runtime

Single-process Python 3.10+ standard-library CLI (`depreciation.py`) with public HTTP sources, CSV and JSON decoding, annual calculations and integrity-checked local file storage. No database, package installation, server or credentials. `VERSION` is authoritative; `+m0` means no migrations. `lib/historical_sources.py` supplies the Spanish historical source query and parser contracts, with HTTP/cache handling centralised in the CLI. `lib/__init__.py` identifies the importable runtime helper package. Development and maintenance tools remain in `util/`.

## Components and current flow

1. `parser()` accepts inclusive base/end years (1975 onwards), positive base amount, primary model, format, output/cache paths, offline/strict behaviour and request retry parameters. All current options and output field names are English.
2. The source planner constructs only the relevant historical and modern source queries and obtains comparable 1998 overlap when bridging the regimes. Modern-only requests preserve existing URLs and support the previous cache. Historical sources from IMF/FRED and World Bank WDI are described in `lib/historical_sources.py`; ECB and Eurostat source contracts are in `depreciation.py`. Exact definitions are in [methodology](METHODOLOGY.md).
3. A public request is validated before its response is saved; explicit offline mode reads only cached payloads and verifies source URL plus SHA-256. Data-source failures are logged in metadata and required source failures prevent a misleading estimate.
4. Provider parsers validate positive observations and preserve available flags; M3 annual values require twelve monthly observations. Annual output always spans the requested dates; missing observations are represented explicitly.
5. The model layer compares M3 and real output in the correct monetary area, links annual cost factors across the historical boundary, inverts the cumulative factor for retained value, and computes independent price/deflator and gross M3 contrasts. Growth uses comparable source/area denominators, not raw cross-area ratios. The 1999 overlap is a source requirement, not evidence that the euro was Spain's legal currency in 1998. See [DEC-004](decisions/DEC-004/DEC-004.md) and [DEC-005](decisions/DEC-005/DEC-005.md).
6. Output is semicolon CSV (optional decimal comma, 10 significant digits) or JSON, with companion metadata recording source receipts, model definitions and availability. Generated files remain under `target/` and `tmp/` by default; `--output` and `--cache-dir` allow caller-chosen paths.

## Stabila workflow

[REQ-014 through REQ-018](REQUIREMENTS.md#approved-stabila-design) define the approved extension. Only the data producer exists today. The [README](../README.md#prepare-a-stabila-input-file) shows how to select the intended input path explicitly.

| Stage | Responsibility | Availability |
| --- | --- | --- |
| `depreciation.py` | Retrieve and validate observations, build annual monetary indices and record source provenance. | Available. The default CSV still goes to `target/depreciation.csv`. |
| `data/depreciation.csv` and `data/depreciation.csv.metadata.json` | Keep one local calculation and its provenance together for repeated queries. | Available through `--output`. The new default is pending. |
| `lib/stabila.py` | Read annual indices and apply the [Stabila conversion](METHODOLOGY.md#stabila-conversion) in both directions. | Planned. |
| `stabila.py` | Take a year and an amount in EUR or STB and report the equivalent in the other unit. | Planned. |
| `target/stabila.csv` | Store the annual conversion table derived from the same input. | Planned. |

The intended query forms are `python stabila.py --year 2025 --eur 1000` and `python stabila.py --year 2025 --stb 1000`. These examples describe the future interface. The [working Python example](../README.md#calculate-stb-from-the-csv) can be used today.

### Data boundaries

- **Producer.** Keep the raw HTTP responses under the existing cache path. Finish writing both the annual CSV and its metadata before starting downstream work. The producer currently writes the files separately.
- **Reader.** Use `year` to locate the anchor and target observations and `monetary_index_base100` for their values. In a file exported with another primary model, `data_status` and the metadata's `pending_years` refer to that model. Inspect the monetary column itself. Handle the UTF-8 byte-order mark, semicolon separator and optional decimal comma.
- **Refresh.** Use one snapshot for the full comparison. Regenerate derived amounts after replacing the input. Preserve the previous pair separately when a past result must remain reproducible. A converter can work offline even when the provider cache is absent.

[DEC-006](decisions/DEC-006/DEC-006.md) defines the benchmark. [DEC-007](decisions/DEC-007/DEC-007.md) explains why retrieval and conversion have separate entry points.

## Boundaries

| Path | Ownership |
| --- | --- |
| `depreciation.py`, `lib/`, `VERSION`, `requirements.txt` | Runtime code, version and dependency declaration. |
| `tests/` | Standard-library regression/CLI, provider and cleanup tests; synthetic observations unless a fixture is explicitly marked as captured data. |
| `util/` | Reusable development utility; never part of monetary output. |
| `data/` | Local input for subsequent calculations. Outside the source ZIP and cleanup utility scopes. |
| `examples/` | Explicitly documented reference captures and provenance, not runtime-generated cache. |
| `docs/evidence/previous-package/` | Unchanged original documentation, not the current authoritative English methodology. |
| `tmp/`, `target/`, `bin/` | Ignored local/generated directories and files. |

## Risks and assumptions

- M3 divided by real GDP assumes constant velocity and is a theoretical monetary scenario, not the observed price index. National/EA monetary measures differ in geography and historical definition; see DEC-004.
- Provider release lag, changing definitions, revisions, incomplete years and network failures can make model factors unavailable. Historical captured data are distinct from current feeds.
- Currency and area are reported row by row. Raw source levels are in their published units and are not directly comparable across regimes. Model factors and base-year value are comparable as an explicitly linked scenario.
- Cache files and output are not a transactional multiprocess database; use separate output/cache paths for concurrent runs, as documented in [development](DEVELOPMENT.md).
