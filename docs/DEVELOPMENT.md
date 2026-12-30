# Development guide

## Toolchain and source of truth

- Runtime: Python 3.10+ using only standard library, no packages to install (`requirements.txt`); verified Python 3.12.16 on Linux. No dependency installations, restores, upgrades or third-party renderer were run. The available Git version at project creation was 2.56.1.
- `VERSION` is authoritative, used by `depreciation.py`, request user agent, metadata and archive name. The historical extension established baseline version `0.2.0+m0`, as expressly specified by the user. Prior agent-assigned draft labels are not authorised application versions. The filename change is explicitly requested and documented; no release was published. SemVer numeric precedence ignores build metadata, which here records no migrations (`m0`); there is no database or migration manifest. Previous archives and the prior standalone script were not edited.
- No package manager, external build system, lint/format config, type checker or CI is configured. The local checks use built-in unittest, AST parsing and a project/documentation check. Do not claim unconfigured checks have passed; see DEB-002. There are no repository-local required skills specified. If shared skills are added, synchronise `.agents/skills/` and `.claude/skills/`. The Library skill was used for local archive delivery, not as a runtime dependency.
- Work from the Git checkout root. Check the branch and pending changes with `git status -sb` and the base commit with `git log -1 --oneline`. Follow [AGENTS.md](../AGENTS.md) for version increments and approval gates. Tests use isolated Git fixtures.

## Web calculator

The browser resolves `../data/depreciation.csv` relative to `html/index.html`. Keep the five application assets in `html/` and the operator input in the sibling `data/` directory. [DEC-009](decisions/DEC-009/DEC-009.md) records the hosting layout. See [README](../README.md#use-the-web-calculator) for usage and [DEC-008](decisions/DEC-008/DEC-008.md) for the network and cache design. The page runs directly from source without a frontend build step or external packages. `util/build_zip.py` includes the five web assets and excludes the operator's `data/` directory. Keep the worker's cache version in `html/sw.js` aligned with [VERSION](../VERSION) when releasing changes to the shell.

### Web distribution

```bash
python -B util/build_zip.py --web
```

This creates `target/dist/stabila-pwa-<version>.zip` with five assets under `html/`. The filename uses the full value in [VERSION](../VERSION). Extract at the site project root and add `data/depreciation.csv` separately. Previous local `stabila-web` archives used a flat layout and cannot reproduce the new paths. The default `python -B util/build_zip.py` still packages the complete source tree under its original prefix. Both read `VERSION`, verify CRC and refuse existing destinations. The web archive needs the operator's separately supplied CSV. For mobile installation, see the [browser installation requirements](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable) and [service worker registration requirements](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerContainer/register).

### Preview and checks

Run these commands from the checkout root. The preview needs the operator's CSV and binds to loopback port 8000. Open `http://127.0.0.1:8000/html/`. The preview redirects `/` and `/html` there and serves only the five assets and CSV. Stop it with Ctrl+C before reusing that port.

```bash
python -B util/serve_web.py
```

In another terminal, run the focused tests or the entire suite.

```bash
python -B -m unittest discover -s tests -p test_web.py -v
python -B -m unittest discover -s tests
python -B util/verify_project.py
python -B depreciation.py --version
git diff --check
```

A static test checks asset locations and manifest URLs in `tests/test_web.py`. The two browser tests run when `chromium` or `chromium-browser` is available. Otherwise unittest reports skips. They serve synthetic CSVs from an isolated subdirectory on an ephemeral loopback port and use temporary browser profiles under `tmp/tests/`. The tests cover both languages, narrow and wide layouts, unrounded conversions, all three inputs, years, reset, invalid amounts, decimal commas, quoted fields, pending values, data refresh, rejected replacement and cached recovery. They exclude the service worker to test CSV recovery independently.

### Help link verification on 2026-12-30

The [focused browser tests](#preview-and-checks) open **How it works** at 360 and 1100 CSS pixels in both languages. They check the exact repository URL, translated text, accessible new-tab description, focus, layout, link attributes and unchanged amounts after closing. The tests keep external navigation disabled.

A separate check in Chromium 159 on Linux used the operator's 30 December CSV on loopback. At 320, 390 and 1280 CSS pixels, the dialog opened at its heading. Tab reached the repository link and Escape closed the dialog. After an online visit, an offline reload recovered the cached shell (`0.3.2+m0`) and annual data at both `/html/` and `/stabila/html/`. Opening the external repository still requires connectivity. These checks used browser emulation.

### PWA verification on 2026-12-28

All 56 tests passed on Linux with Python 3.13.18, including both Chromium tests. The project verifier matched nine decisions and checked links in 21 documents. With Chromium 159 on Linux the calculator loaded the user-maintained CSV at `/html/` and under the simulated GitHub Pages prefix `/stabila/html/`. The worker scope followed the page directory in both runs. The CSV was retrieved from `/data/depreciation.csv` and `/stabila/data/depreciation.csv`, respectively. Desktop and mobile emulation at 1280, 390 and 320 CSS pixels showed no horizontal page overflow. The browser reported no installability errors and an active service worker. After an online visit, network emulation was switched offline and the page reloaded. It reported cached data, with EUR 1,000 in 2000 equal to 1,000 STB and EUR 2,562.46 in 2025. The 2026 row was pending. A physical phone installation and a public HTTPS deployment were not tested.

To repeat manually, open the preview in a fresh browser profile, check the manifest and active worker in developer tools, wait for a successful CSV load, switch the network offline and reload. Check the saved-data indication and edit all three fields. Reconnect and verify that the page requests the CSV again. Use isolated data for refresh tests and keep the original snapshot intact.

## Setup and local launch

```bash
python --version
python -B depreciation.py --version
python -B depreciation.py --help
```

Fresh example for arbitrary dates starting from 1975 (network and provider access required):

```bash
python depreciation.py --base-year 1975 --end-year 2026 --base-amount 1000 --decimal-comma
```

For a verified run using isolated paths see [ECB bridge verification](#ecb-bridge-verification). The source layer needs both years of the euro-area series in 1998 and 1999 to bridge the regimes. No cross-area stock division or substitution is performed if a query fails.

## Repository map and generated files

- `depreciation.py` is the entry point; `lib/historical_sources.py` contains historical source descriptors and parsers. Keep the `lib/` package (including its `__init__.py`) and `VERSION` alongside `depreciation.py`. Default generated output uses `target/depreciation.csv` or JSON and cache uses `tmp/cache_depreciation/` under the script directory; explicit `--output`/`--cache-dir` paths remain caller-relative when not absolute.
- `docs/`, `examples/reference/` (prior modern capture), `examples/historical_reference/` (new live historical capture), `tests/`, `util/` are maintained project sources/reference data.
- `tmp/`, `target/`, `target/dist/`, and root `bin/` are local/generated; ignored by Git and omitted from archives. The legacy `/.cache_depreciacion/` path is ignored too.
- Ordinary cache/output files are not transactional or marked for automated deletion. Use separate cache/output paths per concurrent process (DEB-003/004). The captured reference datasets are never changed by normal offline replay.

## Cleanup utility

`util/cleanup.py` provides a conservative **POSIX-only** guard for opt-in disposable task directories using directory descriptors, `O_NOFOLLOW` and cooperative advisory locks. Unsupported environments fail closed; tracked/unverifiable resources are protected.

```bash
python -B util/cleanup.py --help
python -B util/cleanup.py --scope all
python -B util/cleanup.py --scope temporary
python -B util/cleanup.py --scope build
python -B util/cleanup.py --scope debug
python -B util/cleanup.py --scope distribution --include-dist
```

All are dry runs. `--scope all` skips `target/dist/` unless explicitly paired with `--include-dist`. Distribution cleanup requires the separate `--include-dist` flag and appropriate approval for deletion. `--apply` is deliberately not the default and is permitted only for eligible, owned and sealed workspaces. No `--apply` on the real candidate has been executed; isolated regression fixtures exercise deletion. Reports distinguish `would remove`, `removed`, `skipped`, `failed`. The utility returns non-zero for deletion failures. Unmarked resources are preserved intentionally.

Producer opt-in example (a new workspace, never an existing directory):

```python
from pathlib import Path
from util.cleanup import owned_workspace

with owned_workspace(Path.cwd(), "temporary", "my-job") as workspace:
    (workspace / "result.txt").write_text("disposable generated data", encoding="utf-8")
```

Close resources before exiting and never reopen/modify sealed workspaces. `temporary` → `tmp/`, `build` → `target/`, `debug` → `tmp/debug/` (or `target/debug/` with `debug_target=True`), `distribution` → `target/dist/`. The guard verifies exact metadata manifests, locks, links and Git protection. Arbitrary uncooperative processes cannot be detected universally. Do not add a marker manually to adopt existing files; reference artifacts are out of scope.

## Verification record for the original ZIP deliveries

### Automated and offline checks

```bash
python -B -m unittest discover -s tests -v
python -B util/verify_project.py
python -B depreciation.py --base-year 1975 --end-year 1998 --offline --strict --cache-dir examples/historical_reference/cache --output target/retained-value-1975-1998.csv
python -B depreciation.py --base-year 2008 --end-year 2026 --offline --strict --cache-dir examples/reference/cache --output target/modern-replay.csv
```

All 51 automated tests passed: 26 runtime tests, 11 historical source adapter tests, 14 cleanup tests. They exercise source routing, provider validation, arbitrary historical ranges, a synthetic multi-year bridge with deliberately incomparable source levels, missing overlap, compounding exact 1% annual value loss, appreciation, cache integrity, version and CLI/path behaviour. The modern offline replay emitted 19 rows and agreed numerically with the reciprocal of the prior archive's replacement-cost values (EUR 1,000 base). Incomplete 2026 was pending in that snapshot; the optional national CPI was absent from the legacy cache and generated the explicit compatibility warning. The historical offline replay emitted 24 complete monetary rows, zero warnings, and agreed numerically with the real live historical run. The original source evidence and capture bytes were preserved.

### Live checks

The historical-source contributor retrieved all six exact 1975–2026 historical descriptors using `urllib.request`, parsed the raw public responses and confirmed HTTP 200: 288 monthly M3 observations covering 1975–1998; 24 annual years for each of the four WDI national-account series covering 1975–1998; Spain national CPI 1975–2025 with 2026 unreported. The runtime contributor queried the six Eurostat descriptors with 1998–1999 dates and confirmed HTTP 200 and both years of all six. ECB adjusted M3 index and M3 stock requests for 1998–1999 timed out twice (18 and 35 seconds each); an additional 1998–2026 direct `urllib.request` probe also timed out for both (12-second timeout). Those probes left the overlap unverified until [TSK-014](#ecb-bridge-verification).

Exact live CLI command exercised in the project:

```bash
python -B depreciation.py --base-year 1975 --end-year 1998 --format json --output target/historical-live.json --cache-dir tmp/historical-live-cache --timeout 15 --retries 0
```

Result: exit 0, 24 annual rows, no selected-model pending years, no warnings. Eight captured responses and sidecars were copied unchanged to `examples/historical_reference/cache/`, checked against each SHA-256, then replayed offline with current version. This is an actual historical run, not a full mixed-regime run. A refreshed complete 1975–current calculation requires a functioning ECB API; see DEB-005.

### Hygiene and packaging checks

```bash
python -B -c "import ast, pathlib; paths=[pathlib.Path('depreciation.py'),*pathlib.Path('lib').glob('*.py'),*pathlib.Path('tests').glob('*.py'),*pathlib.Path('util').glob('*.py')]; [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in paths]; print('Parsed', len(paths), 'Python sources')"
python -B util/build_zip.py --help
python -B util/build_zip.py
```

The archive builder produces a source-only ZIP under `target/dist/` without overwriting existing files. It contains root metadata, the entry point and `lib/` runtime package, documentation, tests, reusable utilities and explicit reference evidence. It excludes generated directories, `.git`, secret files, virtual environments and bytecode. Sorted ZIP paths and fixed timestamps make the archive deterministic for a given source tree. No external dependency is needed. The version is taken from `VERSION`, including `+m0`. Verify archive CRC, exact contents, exclusions, extraction and CLI replay before delivering. The README contains an informative description of the flow; no PlantUML diagrams were required. No external formatting, lint, type-check or coverage check is configured or claimed.

Preflight verification passed: AST parsed eight Python files, the static verifier found five valid decision records and relative links in 17 current documents; cleanup dry run preserved all unmarked output/cache resources. The project source allowlist was copied under `tmp/verification/preflight/depreciation/` and `python -B util/build_zip.py` executed there. The preflight ZIP had 69 files, passed CRC and byte-for-byte contents comparison with the allowlist, excluded `bin/`, `tmp/`, `target/`, `.git/` and bytecode, and was extracted under `tmp/verification/preflight-extracted/depreciation/`. Static checks, all 51 tests, version, both strict replay commands and byte-identical historical CSV comparison passed from the extracted copy. The prior eight raw responses, their sidecars, original example CSV and metadata, archival Markdown/PDF, supplied AGENTS/CLAUDE/LICENSE and ignore rules match the received project bytes. The final archive is built from the same verified source with this verification note appended.

### User-specified version correction (REQ-012, TSK-010)

`python -B depreciation.py --version` returned exactly `0.2.0+m0`; `python -B util/verify_project.py` and all 51 unit tests passed. Replayed both captured year ranges with `--offline --strict` into `target/version-correction/` and byte-compared their CSVs against the prior candidate outputs; both are unchanged. The historical reference result metadata was regenerated by that normal CLI run with version `0.2.0+m0`; original provider raw bytes and legacy evidence remain unchanged. The archive builder uses the corrected version directly from VERSION. No application calculation, source URL or dependency change was made.

### Runtime library layout (REQ-013, TSK-011)

`lib/historical_sources.py` is byte-identical to the previous root helper. The entry point and parser tests import from `lib.historical_sources`; the archive builder includes `lib/` and the static verifier requires the new package without a duplicate root helper. `python -B depreciation.py --version` returned `0.2.0+m0`; `python -B util/verify_project.py`, all 51 unit tests, AST parsing of nine Python source files, and both strict offline replays passed. The 1975–1998 and 2008–2026 CSVs compare byte-for-byte with the previous candidate outputs. The historical data, source query definitions, calculations, and application version are unchanged. The prior archive and its reference data are preserved. DEB-005 was still open at that point.

## Repository verification

On 2026-12-28 with Python 3.13.18 on Linux, unittest discovered and passed 53 tests across three modules (27 CLI and calculation, 11 historical sources, 15 cleanup). The former `test_depreciacion.py` imported the obsolete Spanish module. Its checks now use the English interface. The static verifier and whitespace checks passed. No repository-specific skills are required.

```bash
python -B -m unittest discover -s tests -v
python -B util/verify_project.py
python -B depreciation.py --version
python -B depreciation.py --help
python -B util/cleanup.py --scope all
git diff --check
```

Five cleanup tests initially failed because a directory descriptor opened before production returned an empty listing at sealing, even for a populated directory. The producer now opens a fresh descriptor relative to the locked workspace for the inventory. Older mismatched manifests remain protected. Cleanup verification used disposable test fixtures and a dry run on the checkout.

### ECB bridge verification

The user reported success with `--timeout 60`. On 2026-12-28 the following CLI runs reproduced that result with the original version and then the new default. Use fresh output and cache paths for independent checks. The timeout applies to each request attempt across all providers. The default allows one retry for transient failures.

```bash
python -B depreciation.py --base-year 1975 --end-year 2026 --format json --output target/bridge-check/live.json --cache-dir tmp/bridge-check/live --timeout 60 --retries 0
python -B depreciation.py --base-year 1975 --end-year 2026 --format json --output target/bridge-check/default.json --cache-dir tmp/bridge-check/default --strict
python -B depreciation.py --base-year 1975 --end-year 2026 --format json --output target/bridge-check/replay.json --cache-dir tmp/bridge-check/default --offline --strict
cmp target/bridge-check/live.json target/bridge-check/default.json
cmp target/bridge-check/default.json target/bridge-check/replay.json
```

Both live runs retrieved 14 sources without warnings. The first used `0.2.0+m0` with retries disabled. The second used `0.2.1+m0` in strict mode with the default timeout. The three JSON tables were byte-identical. Metadata varies by version, download time and mode. Future releases of provider data may change the live results.

The checks matched the SHA-256 receipts to the downloaded responses, verified the twelve distinct monthly periods per year in each ECB CSV and compared their means to the annual rows. Both years appeared in both receipts' `valid_years`. Rounded values from the check are shown below.

| Year | M3 index months | M3 stock months | Mean index | Mean stock (EUR millions) | Real GDP index (EA) | Retained EUR (1975 base of 1,000) |
| --- | --- | --- | --- | --- | --- | --- |
| 1998 | 12 | 12 | 47.025875 | 4,339,638.500 | 78.431 | 114.833947 |
| 1999 | 12 | 12 | 49.703961 | 4,544,253.083 | 80.798 | 111.925498 |

The 1999 amount matched the 1998 retained amount multiplied by the euro-area real GDP growth factor and divided by the euro-area M3 index growth factor. Of 52 rows, 51 had monetary estimates. Only 2026 was pending, with ten months in both ECB series. These checks resolve [DEB-005](TECHNICAL_DEBT.md). The [methodological limitations](METHODOLOGY.md) still apply.

## Operator snapshot verification

The [README examples](../README.md#annual-stabila-values) use the 2026-12-30 snapshot generated at 17:45:46 UTC by `0.3.1+m0`. Its CSV SHA-256 is `8618291e4ae282b402215f72caabd95fdf87117772c0df5c92a333f82cb1a55f`. The two ECB M3 series cover January through November 2026. The model requires all twelve months, so 2025 is the latest usable year. The revised 2025 monetary index leaves the displayed quotes and amounts unchanged at the precision in the table.

The following commands require the matching 14 responses and receipts in the local cache. Use a fresh output directory for each replay. Run the comparison from the Git checkout, which includes the operator data. The ZIP archives omit these files.

```bash
python -B depreciation.py --base-year 1975 --end-year 2026 --model monetary --offline --strict --cache-dir tmp/cache_depreciation --output target/snapshot-2026-12-30/depreciation.csv
cmp data/depreciation.csv target/snapshot-2026-12-30/depreciation.csv
git -c core.whitespace=cr-at-eol diff --check -- data/depreciation.csv
```

The replay with `0.3.2+m0` matched all 52 rows byte for byte. All 14 source digests matched the operator metadata. The 50 inflation rates agreed with adjacent monetary indices to within 0.0000001 percentage points. The metadata preserves the generating version, timestamp, retrieval mode and cache paths. The CSV writer uses CRLF, so the whitespace check treats the carriage return as part of the line ending.

## Stabila example verification

The byte comparison below describes the original schema. For the extended schema, compare the pre-existing fields as in [annual inflation verification](#annual-inflation-verification).

The original examples used the local `data/depreciation.csv` generated on 2026-12-28 at 15:46:35 UTC by version `0.2.1+m0`. The companion metadata reports a 1975 base, EUR 1,000, model `monetary`, end year 2026 and no warnings. The CSV SHA-256 was `198f8800153023a60e2aec5c47a82b95bd2ff7569863e457e9a62257c0fc35c8`. The input pair belongs to the user and is outside the source archive. The bundled reference captures omit 2000.

To reproduce the check, use a separate project copy with a fresh `data/` directory. For this verification the isolated copy at `tmp/stabila-docs-check/` contained `depreciation.py`, `VERSION` and the runtime `lib/` package. The sibling `tmp/cache_depreciation/` contained the matching raw responses and receipts. Run from the isolated copy only. An existing CSV and metadata at the destination would be overwritten.

```bash
python -B depreciation.py --base-year 1975 --end-year 2026 --model monetary --output data/depreciation.csv --offline --cache-dir ../cache_depreciation
```

From the original checkout root, compare the CSV and run the repository checks.

```bash
cmp data/depreciation.csv tmp/stabila-docs-check/data/depreciation.csv
python -B util/verify_project.py
python -B -m unittest discover -s tests
git diff --check
```

The offline replay produced a byte-identical CSV. The online download example was checked via that replay to preserve the original inputs. A fresh online run can produce revised data. The [README Python example](../README.md#calculate-stb-from-the-csv) returned exactly 1,000 STB for EUR 1,000 in 2000 and 390.25 STB in 2025. The reverse query returned EUR 2,562.46 for 1,000 STB in 2025. The example rejected the blank 2026 index. Decimal arithmetic confirmed all ten table rows, the three product prices and round trips for all 51 available years.

These are checks of the documented formulas and existing data producer. The planned converter and default path change are tracked separately in [TSK-017 and TSK-018](ROADMAP.md).

## Annual inflation verification

On 2026-12-29, all 57 tests passed on Linux with Python 3.13.18, including 28 CLI and calculation tests and both Chromium tests. The project verifier, Python syntax checks and `git diff --check` passed. No repository skills are required.

Run the [repository checks](#repository-verification) and the commands below from the checkout root. Use fresh output paths to preserve earlier results. The first two replays require the local cache for the exact 1975–2026 queries. The other two use the bundled captures.

```bash
python -B -m unittest discover -s tests -p test_depreciation.py -v
python -B depreciation.py --base-year 1975 --end-year 2026 --model monetary --offline --strict --cache-dir tmp/cache_depreciation --output target/annual-inflation/depreciation.csv
python -B depreciation.py --base-year 1975 --end-year 2026 --model monetary --offline --strict --cache-dir tmp/cache_depreciation --format json --output target/annual-inflation/depreciation.json
python -B depreciation.py --base-year 1975 --end-year 1998 --offline --strict --cache-dir examples/historical_reference/cache --output target/annual-inflation/historical-replay.csv
python -B depreciation.py --base-year 2008 --end-year 2026 --offline --strict --cache-dir examples/reference/cache --output target/annual-inflation/modern-replay.csv
```

The full replay preserved all 85 existing columns in all 52 rows of the [operator snapshot](#stabila-example-verification). The new last field held 50 annual rates from 1976 through 2025. It was empty in CSV and `null` in JSON for the base year and incomplete 2026. The 1999 rate used the 1998 and 1999 euro-area observations. A separate check against consecutive source values covered all seven models, a different base amount and `--decimal-comma`.

The historical replay preserved the original fields in all 24 rows. The modern replay matched the 17 annual cost changes in the earlier Spanish table within 0.00000001 percentage points. The expected warning about missing optional national CPI applied only to the older modern cache.

In a separate loopback check, Chromium loaded the original CSV and refreshed to the extended CSV at both the English local path and the Spanish project-prefixed path. EUR 1,000 in 2024 remained 398.42 STB and EUR 1,020.94 in 2025. The 2026 option stayed disabled. The application shell was unchanged.

The [source archive](#hygiene-and-packaging-checks) and [web archive](#web-distribution) were built in an isolated copy. Both filenames preserved `0.3.1+m0`. CRC and content comparisons passed for all 81 source files and five web assets. The extracted CLI reproduced the full CSV and JSON tables byte for byte.
