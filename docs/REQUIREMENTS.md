# Requirements

These requirements are derived from the user's preceding project request, the delivered standalone implementation, and the explicit request to generate the project according to `AGENTS.md` and ignore `bin/`. ZIP delivery requirements describe the original packaging work. Subsequent development takes place in the Git repository.

| ID | Status | Requirement | Authority / verification |
| --- | --- | --- | --- |
| REQ-001 | approved | Supply a Python CLI for annual equivalent euro amounts (default EUR 1,000 in 2008) with a selectable final year; the current retained-value convention is specified by REQ-010. | Previous user request; CLI tests and `--help`. |
| REQ-002 | approved | Preserve the monetary scenario based on M3 divided by real GDP with constant velocity, and independent HICP, GDP/consumption deflator and M3 contrasts; explain each index, source, rationale and exponent. The historical geography and source changes are specified by REQ-008–009. Never claim these scenarios are observed inflation. | Prior methodology and user request; calculation tests and methodology. |
| REQ-003 | approved | Retrieve the relevant ECB and Eurostat source series and, for the historical extension, the documented FRED/IMF and World Bank WDI series, calculate annual rows, output CSV or JSON with annual variation, indices, availability and reproducible metadata; no fabricated data for incomplete years. | Prior user request and implementation; offline and source parser tests. |
| REQ-004 | approved | Provide README, requirements, project documentation, exact source evidence and the CLI package with applicable project/version and verification rules from AGENTS.md. New project documentation and rewritten docstrings are in English. | Current request and supplied AGENTS.md; documentation and archive checks. |
| REQ-005 | approved | Preserve supplied AGENTS.md, CLAUDE.md, GPL v3 LICENSE and existing ignore rules; add root `/bin/`, retain `/tmp/` and `/target/` ignores, and exclude generated directories from the source archive. | Explicit user request and supplied files; byte comparison and Git ignore check. |
| REQ-006 | approved | Maintain reproducible generated-file boundaries, safe reusable cleanup utility, version convention `a.b.c+mN` and the relevant documentation records required by AGENTS.md. | Explicit adoption of AGENTS.md; checks and dry runs. |
| REQ-007 | approved | Deliver a complete local ZIP; retain source and regression tests and the prior captured data snapshot for offline reproduction. Do not commit, push or publish without explicit additional authorization. | User's archive request; archive integrity and offline smoke check. |

## Approved historical extension

| ID | Status | Requirement | Authority / verification |
| --- | --- | --- | --- |
| REQ-008 | approved | Support arbitrary inclusive annual ranges starting from 1975, dynamically selecting historical Spanish and euro-area series. | User approved historical extension and complete ZIP; regression tests. |
| REQ-009 | approved | Chain within-area annual monetary changes, using Spain through 1998 and euro-area growth from 1999, with comparable 1998 overlap; never divide Spanish stock by euro-area stock. Missing periods must not be silently interpolated. | User approved proposed transition; deterministic chain tests. |
| REQ-010 | approved | Preserve the remaining-value orientation of the English standalone script, with raw source provenance, model exponents and annual availability. | User's preceding approved request; reciprocal and missing-data tests. |
| REQ-011 | approved | Rename the entry point to `depreciation.py`, revise English methodology, README, test suite and full local ZIP. Retain generated-directory exclusions and prior evidence. | Explicit user request; archive verification. |
| REQ-012 | approved | Use application version `0.2.0+m0` exactly for the historical extension delivery. Do not infer alternate version numbers for that delivery. | Explicit user correction; `VERSION`, CLI, metadata and archive name checks. |
| REQ-013 | approved | Place the historical-source runtime helper at `lib/historical_sources.py`; keep `lib/` importable and included in the distributable. | Explicit user request; import, archive and replay verification. |

## Approved Stabila design

On 2026-12-28 the user approved the annual unit, monetary definition, conversions and local workflow, and requested documentation with a fixed EUR 1,000 example. These requirements describe the intended design. The current CLI produces the input data. The separate Python converter and change of default destination are pending. The web calculator is described below.

| ID | Status | Requirement | Authority / verification |
| --- | --- | --- | --- |
| REQ-014 | approved | Define Stabila (STB, symbol S̅) as an annual reference unit. One STB equals the modelled value of one euro in 2000. Keep this anchor independent of the download base year and amount. | User approval of the definition. EUR 1,000 in 2000 must equal exactly 1,000 STB. |
| REQ-015 | approved | Use the retained monetary index from REQ-002, REQ-009 and REQ-010. Quote EUR per STB as the 2000 index divided by the valuation year's index. Divide EUR by this quote to obtain STB and multiply STB by it to obtain EUR. Keep other models separate. | User approval of the formulas and examples. Check both directions against the [methodology](METHODOLOGY.md#stabila-conversion) and [DEC-006](decisions/DEC-006/DEC-006.md). |
| REQ-016 | approved | Preserve unavailable values. Without a usable 2000 index no quote can be computed. Without a usable target index that year has no quote. Never substitute a different model or fill gaps. | Application of REQ-003 and REQ-009 to the approved monetary definition. Check the pending year in the [example](../README.md#annual-stabila-values). |
| REQ-017 | approved | Use `data/depreciation.csv` and its companion metadata for subsequent local processing. Make this the default CSV destination in the planned workflow. Preserve explicit output paths and separate the raw response cache from this input. | User specified the download location and approved the architecture. See [DEC-007](decisions/DEC-007/DEC-007.md). |
| REQ-018 | approved | Separate retrieval from conversion. Provide reusable calculations in `lib/stabila.py`, annual EUR ↔ STB queries through `stabila.py` and a derived table at `target/stabila.csv`. Read the local data independently of the network. | User approval of the proposed workflow. Verify the planned interfaces against [architecture](ARCHITECTURE.md) and the reference examples. |

## Approved web calculator

The user approved this browser interface and version `0.3.0+m0` on 2026-12-28. It complements the separate Python work in REQ-017 and REQ-018.

| ID | Status | Requirement | Authority / verification |
| --- | --- | --- | --- |
| REQ-019 | approved | Offer a responsive mobile PWA with inline interface styles, scripts and graphics. Detect Spanish or English from the device or browser. | User request and follow-up. Check narrow and desktop layouts in both languages. |
| REQ-020 | approved | Synchronise three editable amounts for EUR in year A, STB and EUR in year B. Use independently selectable years and the monetary definition in REQ-014–016. | User selected the three-field interface. Verify editing each amount and changing both years. |
| REQ-021 | approved | Fetch the user-maintained CSV at the project-relative path `data/depreciation.csv`. Prefer current network data and reuse previously cached valid data during interruptions. First use needs connectivity. | User specified the source and refresh model. Verify initial load, updated values, unavailable years and interrupted connections. |
| REQ-022 | approved | Keep the entire web application in `html/`, including the page, manifest, service worker and installation icons. Preserve the sibling `data/` directory and use `../data/depreciation.csv` from the page. Support the repository prefix on GitHub Pages. | User requested the relocation and identified GitHub Pages as the intended host. Verify both local and project-prefixed URLs, installation resources and archive paths. See [DEC-009](decisions/DEC-009/DEC-009.md). |

## Annual inflation

| ID | Status | Requirement | Authority / verification |
| --- | --- | --- | --- |
| REQ-023 | approved | Include the estimated percentage change in cost for each year relative to the preceding year in the annual output of `depreciation.py`. Preserve the existing measures of retained value and the distinction between the monetary scenario and observed prices. | User request on 2026-12-29. Apply REQ-002, REQ-003, REQ-009 and REQ-010 to the selected model. Check consecutive years, gaps and the 1999 transition in CSV and JSON. |

## Calculator help

| ID | Status | Requirement | Authority / verification |
| --- | --- | --- | --- |
| REQ-024 | approved | Link to the [repository root](https://github.com/orencio/stabila) for calculation details from the calculator's help dialog, directly above the close button. Match the interface language, show an external-link icon and open the destination in a new tab. | User approved the placement on 2026-12-30 and specified the exact repository URL. Check the link, keyboard access and layout in Spanish and English under REQ-019. |

## Out of scope and constraints

- No unrelated application features, remote repository creation, commit, publication, deployment, dependency installation or unapproved modification of monetary methodology; REQ-008–011 explicitly authorize the historical extension and retained-value interface.
- The Python tools use Python 3.10+ and the standard library only. The web interface uses native browser APIs. No database or migrations are required. The testing runtime is recorded in DEVELOPMENT.md.
- In the current CLI, output and cache default to `target/` and `tmp/` respectively. REQ-017 changes the planned CSV destination only. Explicit output and cache paths remain supported.
- The captured snapshot is reference evidence, not a current data feed. 2026 was incomplete at capture. Future refreshes are subject to API availability and revisions.
