# Development guide

## Toolchain and source of truth

- Supported runtime: Python 3.10+ standard library, no external dependencies; `requirements.txt` documents this. Verified environment: Python 3.12.16 on Linux and Git 2.56.1. No package install, restore or upgrade was required or executed.
- `VERSION` is the authoritative application version. Format is `a.b.c+mN`: SemVer numeric precedence ignores build metadata, which here records required migration level. This project has no database or migration assets, so `m0` is used. Current version `1.0.1+m0` adapts the previous `1.0.0` standalone package in one local candidate. It is not a published release. New `--version`, generated metadata, request user agent and archive name all use the authoritative value. No parallel metadata-only release or incompatible version masking is permitted.
- No package manager, external build system, lint/format config, type-checker or CI was required for the CLI. This candidate uses Python's built-in unittest and a static project/documentation check. Do not claim unconfigured checks have passed; see DEB-002. There are no repository-local required skills specified. `.agents/skills/` and `.claude/skills/` do not exist in this candidate; if added, vendored shared skills must be synchronised in both discovery paths. ChatGPT Library skill was used for local archive delivery, not as a runtime dependency.
- The source repository was not provided with a `.git/` history. This candidate does not initialise a distribution repository, create a commit or push to a remote. The only `git init` used in verification is an isolated temporary fixture.

## Setup and local launch

No packages are needed. From the project root (or invoke the project script with an absolute path):

```bash
python --version
python -B depreciacion.py --version
python -B depreciacion.py --help
```

Run against the captured example offline:

```bash
python -B depreciacion.py --anio-fin 2026 --offline --cache-dir examples/reference/cache --salida target/reference-check.csv
cmp target/reference-check.csv examples/reference/depreciacion_2008_2026.csv
```

The preceding exact commands ran successfully against the candidate: the generated CSV matched the historical CSV byte for byte. 19 annual rows; eight available source series; 2026 pending; 2008 base amount EUR 1,000. New metadata carries the current application version. Source evidence and original inputs were checked for SHA-256/byte equality with the previous package. No fresh API calls were made during project adaptation; see DEB-005. For a refreshed result, independently run the CLI without `--offline`, with public API access, observing source usage limits and project permissions:

```bash
python depreciacion.py --anio-base 2008 --anio-fin 2026 --importe-base 1000 --decimal-coma
```

This last live command is a future-use example, not an executed check for the current candidate. The earlier reference capture successfully retrieved the eight series. Do not infer the current availability of newer annual data from the preserved snapshot.

## Repository map and generated files

- `depreciacion.py`: direct runtime entry point. User-supplied paths are relative to the caller if not absolute. Default generated output and cache paths now resolve from the project root, even if the script is invoked elsewhere. Previous standalone root defaults are **not migrated automatically**; use `--salida depreciacion.csv` and `--cache-dir .cache_depreciacion` explicitly to reuse the old caller-relative layout if needed.
- `docs/`: requirements, documentation, traceability, and unchanged original source evidence. `examples/reference/`: original captured responses, checksums and historic example. Both are tracked source/reference inputs, not disposable caches.
- `tests/`: executable unittest suite. `util/`: reusable cleanup, project checks and archive builder.
- `tmp/`: local disposable tests, cached responses and diagnostics. `target/`: generated estimates and release artifacts. `target/dist/`: final distributable. `/bin/`: reserved local executables/tool environments if needed. All three are explicitly ignored by Git and omitted from archives. The legacy `/.cache_depreciacion/` path is also ignored.
- Application output writes are not a transactional multiprocess database; use separate `--cache-dir` and `--salida` per concurrent run. The offline source snapshot is never modified by normal replay. See DEB-003 and DEB-004.

## Cleanup utility

`util/cleanup.py` provides a **conservative, POSIX-only** guard for opt-in disposable task directories. Requires Python standard-library directory descriptors, `O_NOFOLLOW` and `flock`; Windows or unsupported environments fail closed. Git is only consulted when an enclosing repository exists; a resource is preserved if its tracked-file status cannot be verified.

```bash
python -B util/cleanup.py --help
python -B util/cleanup.py
python -B util/cleanup.py --scope temporary
python -B util/cleanup.py --scope build
python -B util/cleanup.py --scope debug
python -B util/cleanup.py --scope distribution --include-dist
```

These are dry-run modes. `--scope all` is default and skips `target/dist/` unless explicitly paired with `--include-dist`. Distribution cleanup requires the separate `--include-dist` flag. `--apply` is deliberately not the default; it deletes **only** eligible, owned and sealed workspaces. Obtain applicable approval before using it, particularly for release artifacts. No apply command against the real project was executed; only isolated fixtures exercised that mode. The utility reports `would remove`, `removed`, `skipped`, and `failed`; deletion failures produce exit code 1. Skips are intentional preservation, not failed deletion.

Producer opt-in example (a new workspace, never an existing directory):

```python
from pathlib import Path
from util.cleanup import owned_workspace

with owned_workspace(Path.cwd(), "temporary", "my-job") as workspace:
    (workspace / "result.txt").write_text("disposable generated data", encoding="utf-8")
```

The producer must close resources before context exit and never reopen or modify the sealed workspace. Category mapping: `temporary` → `tmp/`, `build` → `target/`, `debug` → `tmp/debug/` (or `target/debug/` with `debug_target=True`), and `distribution` → `target/dist/`. The utility uses cooperative lock ownership, exact metadata manifests, directory-relative operations, Git protection and symlink/hard-link checks. Unmarked, modified, aborted or active resources are preserved; an arbitrary uncooperative process or hostile same-user filesystem race cannot be detected universally. The current CLI's unmarked outputs and cache are deliberately not eligible; no automatic deletion is promised. Do not add a marker manually to adopt existing files. Reference artifacts are never in cleanup scope.

## Documentation, static and test checks

```bash
python -B -m unittest discover -s tests -v
python -B util/verify_project.py
python -B -c "import ast, pathlib; paths=[pathlib.Path('depreciacion.py'),*pathlib.Path('tests').glob('*.py'),*pathlib.Path('util').glob('*.py')]; [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in paths]; print('Parsed', len(paths), 'Python sources')"
```

The test suite uses isolated synthetic observations and fixtures; it validates parsing, models, missing years, cache integrity, CLI options/version/defaults, reporting and guarded cleanup. Static verification parses Python syntax without creating bytecode, checks stable record IDs/decision index and local documentation links. No third-party formatting, lint, type-check or coverage check is configured or claimed. The README contains an informative Mermaid diagram; there are no PlantUML source/SVG pairs in this project, so no renderer was installed or run.

The ignore verification uses a disposable Git repository and no commits:

```bash
mkdir -p tmp/ignore-verification/repo tmp/ignore-verification/empty-template
cp .gitignore tmp/ignore-verification/repo/.gitignore
git init --quiet --template="$(pwd)/tmp/ignore-verification/empty-template" tmp/ignore-verification/repo
git -C tmp/ignore-verification/repo check-ignore -v -- bin/example tmp/example target/example
```

This check passed for `/bin/`, `/tmp/` and `/target/`; `examples/reference/cache/example.csv` was confirmed not ignored. The supplied `AGENTS.md`, `CLAUDE.md` and `LICENSE` were byte-compared against their supplied copies, and the original evidence/snapshot was compared with the prior delivery. No secret-bearing files were read.

## Build and distribution

The source-only archive covers all current project files using an explicit allowlist (root metadata and runtime files; `docs/`, `examples/`, `tests/`, `util/`). It excludes `.git`, secrets, env files, ignored generated directories (`bin/`, `tmp/`, `target/`), bytecode and local caches outside `examples/reference/`. No external packager or runtime dependency needed. The archive builder uses sorted paths, fixed ZIP timestamps and no-overwrite mode; any existing archive must be preserved unless the user approves replacement. The version is taken from `VERSION`, including `+m0`.

```bash
python -B util/build_zip.py --help
python -B util/build_zip.py
```

Build output: `target/dist/depreciacion_euro-1.0.1+m0.zip`. ZIP integrity and offline replay should be checked from an extracted copy inside `tmp/verification/` before delivery. No deployment, publication, Git commit or push is part of this archive workflow. `target/dist/` is preserved by cleanup by default, even with `--scope all`.

## Verification record

The integrated suite passed **32 tests** (18 runtime and 14 cleanup). The static verifier passed: version, ignore rules, three decision records and relative links in 14 current documents. All six Python source files parsed successfully. Help, version and dry-run checks passed. The real-project dry runs preserved unmarked temporary/output resources; no deletion was performed.

An isolated preflight source copy was assembled in `tmp/verification/preflight/depreciacion_euro/`, using the archive builder's source allowlist. The copy was built with `python -B util/build_zip.py`; the resulting ZIP passed CRC integrity (`ZipFile.testzip()`), exact file-set comparison (46 files) and generated-directory exclusions. It was extracted under `tmp/verification/preflight-extracted/`; `python -B util/verify_project.py`, `python -B -m unittest discover -s tests -q`, `python -B depreciacion.py --version` and the offline replay/`cmp` commands above passed from that extracted copy. The final candidate carries the same tested runtime and documentation updated with this verification record. The original source series are verified by the prior capture, not refreshed. See ROADMAP.md, HANDOUT.md, CHANGELOG.md and technical debt for remaining gaps.
