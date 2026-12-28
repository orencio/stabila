# Architecture

## Scope and runtime

Single-process CLI (`depreciacion.py`) using Python 3.10+ standard-library types, argument parsing, HTTP/CSV/JSON parsing, filesystem paths, datetime, statistics and hashing. No persistent database, credentials, framework, remote publication or server. Runtime installation requires no packages (`requirements.txt`). The version string is sourced from `VERSION`, including the `+m0` no-migration marker.

## Components and current flow

1. `parser()` accepts the base/end year, nominal base amount, primary model, format, user-provided output/cache paths, offline/strict behaviour and request retry parameters. CLI field names remain Spanish for backwards usability.
2. `sources()` builds URLs for two ECB and six Eurostat time series. Keys/filters are authoritative in code and explained in [methodology](METHODOLOGY.md). Requests are public and do not require credentials.
3. `get_cached()` acquires live responses or reads source snapshots (explicit offline only). Valid parsing is required prior to new cache writes; offline checks source URL and SHA-256. A request/format error for required indices prevents new table generation. Optional contrast errors remain visible in metadata unless strict mode is chosen.
4. `parse_ecb()` and `parse_eurostat()` parse validated positive observations and retain data flags. `annualize()` uses the simple mean of twelve monthly closes for the M3 annual values; partial years remain unavailable. `make_rows()` constructs the annual range including absent years and normalises each series independently to the base year.
5. `model_factor()` computes a product of base-normalised series with model-specific exponents. The monetary model is adjusted M3 (+1) divided by real euro-area GDP (-1); the five other models are independent outputs. `make_rows()` writes selected and contrast factors, annual/cumulative variations, proxy velocity and flags. No model-specific implicit blend is added.
6. `write_results()` serialises CSV (semicolon, optional decimal comma; 10 significant digits in float fields) or JSON; `write_json()` records companion metadata. Explicit `--salida` and `--cache-dir` paths remain caller-selected, while defaults now point to project `target/` and `tmp/` per REQ-006.

The informative flow diagram is in [README](../README.md#how-it-works); no additional diagram introduces requirements. No PlantUML diagrams were needed for this simple single-process structure.

## Boundaries

| Path | Ownership |
| --- | --- |
| `depreciacion.py`, `VERSION`, `requirements.txt` | Authoritative runtime code, version and dependency declaration. |
| `tests/` | Standard-library regression/CLI and cleanup tests; synthetic observations only. |
| `util/` | Reusable development utility; never part of monetary output. |
| `examples/reference/` | Immutable prior capture including raw cache/sidecars, table and metadata; not active generated files. |
| `docs/evidence/previous-package/` | Unchanged historical source documentation, not the current authoritative English methodology. |
| `tmp/`, `target/`, `bin/` | Ignored local/generated directories; never required tracked files. |

No database/schema or migratable state exists. Caches are replaceable downloads, not durable user state. The previous historical snapshot is deliberately preserved, and a new release must not overwrite those original bytes. Any new computed table belongs under `target/` by default; the caller can deliberately choose another location.

## Risks and assumptions

- `M3 / real GDP` assumes constant velocity, measures a monetary scenario rather than observed CPI, and may diverge for genuine economic reasons. See REQ-002 and DEC-001.
- Network availability, geographic composition, published data availability, flags and revisions affect outputs. The original snapshot is reproducible and is not treated as fresh.
- Cache files and output are not a transactional multiprocess database; concurrent runs should use distinct output paths and cache directories, as documented in [development](DEVELOPMENT.md). No claim of atomic multi-file writes.
