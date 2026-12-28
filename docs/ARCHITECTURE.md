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

The informative flow diagram is in [README](../README.md); no additional diagram introduces requirements. No PlantUML diagrams were needed for this simple structure.

## Boundaries

| Path | Ownership |
| --- | --- |
| `depreciation.py`, `lib/`, `VERSION`, `requirements.txt` | Runtime code, version and dependency declaration. |
| `tests/` | Standard-library regression/CLI, provider and cleanup tests; synthetic observations unless a fixture is explicitly marked as captured data. |
| `util/` | Reusable development utility; never part of monetary output. |
| `examples/` | Explicitly documented reference captures and provenance, not runtime-generated cache. |
| `docs/evidence/previous-package/` | Unchanged original documentation, not the current authoritative English methodology. |
| `tmp/`, `target/`, `bin/` | Ignored local/generated directories and files. |

## Risks and assumptions

- M3 divided by real GDP assumes constant velocity and is a theoretical monetary scenario, not the observed price index. National/EA monetary measures differ in geography and historical definition; see DEC-004.
- Provider release lag, changing definitions, revisions, incomplete years and network failures can make model factors unavailable. Historical captured data are distinct from current feeds.
- Currency and area are reported row by row. Raw source levels are in their published units and are not directly comparable across regimes. Model factors and base-year value are comparable as an explicitly linked scenario.
- Cache files and output are not a transactional multiprocess database; use separate output/cache paths for concurrent runs, as documented in [development](DEVELOPMENT.md).
