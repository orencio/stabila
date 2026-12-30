# Changelog

## 0.3.2+m0 — 2026-12-30 (unreleased)

- **TSK-022 / REQ-024** Add a bilingual link to the [Stabila repository](https://github.com/orencio/stabila) above the close button in the calculator's help dialog. Update the shell cache in `html/sw.js` and the browser checks in `tests/test_web.py`. The external page opens separately. Conversion formulas, local storage and migration requirements are unchanged.

## 0.3.1+m0 — 2026-12-29 (unreleased)

- **TSK-021 / REQ-023** Append `annual_inflation_pct` to the CSV and JSON output of `depreciation.py`. It reports the selected model's year-over-year cost change. Document the formula in the metadata, CLI help, README and methodology. Extend `tests/test_depreciation.py` to cover both formats, model selection, missing years and the 1999 transition. Existing fields keep their meanings and positions. Readers that require an exact column count must allow one additional field. No migrations.

## 0.3.0+m0 — 2026-12-28 (unreleased)

- **TSK-019 / REQ-019–021 / DEC-008** Add the responsive Spanish and English calculator in `html/index.html`, with three linked amounts, two years, a quote chart and validated CSV fallback. Use the approved S̅ symbol in the interface, favicon and installation icons. Provide the manifest and `html/sw.js` for cached access. Add the loopback preview in `util/serve_web.py`, package the web assets in `util/build_zip.py` and test browser behaviour in `tests/test_web.py`. Document use, architecture and verification in the README and project records. The user approved the minor version increment. CLI paths, calculations and migration requirements are unchanged.

- **TSK-020 / REQ-022 / DEC-009** Group the five web assets in `html/` and fetch the sibling CSV with `../data/depreciation.csv`. Update the preview server, both archive layouts, browser tests and hosting documentation. The page now opens at `html/` and the web ZIP uses the `stabila-pwa` prefix. Existing flat preview archives are preserved. No change to the annual data or conversion formula.

## 0.2.1+m0 — 2026-12-28

- **TSK-016 / REQ-014–018** Document the Stabila reference unit, EUR 1,000 examples, calculation from a local CSV and planned workflow in the README, methodology and architecture. Record DEC-006 and DEC-007, requirements, verification and follow-up work. Documentation only. The CLI, default paths, version and user data are unchanged.

- **TSK-012** Consolidate the redundant Spanish test module into `tests/test_depreciation.py`. Restore unittest discovery and preserve checks for flags, provenance, weights and paths.
- **TSK-013** Update the requirements, roadmap, handoff and development guide to distinguish earlier ZIP deliveries from the Git checkout.
- **TSK-014 / DEB-005** Increase the CLI request timeout from 25 to 60 seconds per attempt in `depreciation.py` and test explicit overrides. Advance `VERSION` to `0.2.1+m0`. Record the live ECB overlap in the README, methodology, development guide, debt register and historical example guide. Slow requests may wait longer. Calculations, output schema and retry count are unchanged.
- **TSK-015 / REQ-006** Refresh the directory listing before sealing a disposable workspace in `util/cleanup.py`. Add manifest coverage in `tests/test_cleanup.py`. Existing ownership, lock and deletion checks still apply.

No breaking changes or migrations.

## 0.2.0+m0 — 2026-12-28 (user-specified application version)

- **TSK-006 / REQ-008–009, DEC-004:** Add the historical-source adapter (now `lib/historical_sources.py`) with historical Spanish M3 (IMF/FRED), annual GDP and consumption (WDI), and separate national CPI. Six historical source queries checked against live APIs. Strict parser tests cover malformed, absent, or mismatched observations.
- **TSK-007 / REQ-008–011, DEC-004/005:** Rename the entry point to `depreciation.py` as explicitly requested; preserve the preceding English standalone retained-value formulas and options, expand allowable base year to 1975, link the 1999 transition using comparable euro-area observations in 1998, and report currency, regime, source, units and model weights. Add `cpi-es` comparison and fields. Existing commands using `euro_depreciation.py` must use the new filename. Previous replacement-cost output remains archived evidence; no original artifact overwritten. This is a local candidate, not a published release.
- **TSK-008–009 / REQ-004, REQ-007, REQ-011:** Refresh English README, methodology and project records; add reproducible historical capture, 51 automated tests, archive checks. Historical live 1975–1998 run completed and modern 2008–2026 snapshot reproduced offline. ECB M3 bridge requests timed out; no full live cross-regime verification yet (DEB-005). No external installation, commit, push or deployment.

- **TSK-010 / REQ-012:** Correct the authoritative application version to `0.2.0+m0` on the user’s explicit instruction. Regenerate reference output metadata and the ZIP from the same verified source. Previous draft archives and raw data remain unchanged. No calculation or dependency changes.

- **TSK-011 / REQ-013:** Move the historical runtime helper to `lib/historical_sources.py`, add the standard Python package initializer, update entry point and test imports, documentation, static checks and ZIP source allowlist. Preserve application version `0.2.0+m0` as explicitly required, adapter logic, calculations and source data.

## Earlier project draft (historical agent-assigned label 1.0.1+m0, not an authorised release)

- **TSK-001 / REQ-004, REQ-005:** Initialise the source project from the preceding standalone package; retain supplied AGENTS.md, CLAUDE.md and GPL v3 LICENSE verbatim; preserve existing ignore rules and add `/bin/` plus legacy runtime cache exclusion.
- **TSK-002 / REQ-001–003, REQ-006:** Keep all monetary models, source-series identifiers, CLI option/field names and CSV/JSON calculation logic. Use `VERSION` as the authoritative version (`1.0.1+m0`), with root-relative default generated paths `target/depreciacion.{csv,json}` and `tmp/cache_depreciacion/`. **Compatibility-visible change:** explicit paths still work; old default cache/output paths are not migrated. See DEC-002. Add regressions for version, default paths, explicit relative paths and user-agent version.
- **TSK-003 / REQ-002, REQ-004, REQ-007:** Provide English methodology, source filters, model exponents and limitations; preserve original Spanish methodology and captured raw data/example table unchanged for provenance. See DEC-001, DEC-003.
- **TSK-004 / REQ-006:** Add opt-in, conservative POSIX cleanup utility with dry-run, scope selection, ownership/manifest checks, cooperative locking, Git checks, distribution opt-in and isolated regression tests. Existing unmarked runtime artifacts are intentionally preserved.
- **TSK-005 / REQ-004, REQ-007:** Add README, architecture, development, requirements, decision records/index, roadmap, handoff, debt, archive builder and static verifier; verify the offline reference reproduction and local source ZIP. No commit, push or deployment requested.
