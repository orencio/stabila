# Project handoff

Start with [README](../README.md) for user-facing instructions, [requirements](REQUIREMENTS.md) for approved scope and [decision index](DECISIONS.md) for rationale. [Methodology](METHODOLOGY.md) explains the calculation and [development](DEVELOPMENT.md) records toolchains and exact verification. [Roadmap](ROADMAP.md) tracks work; [technical debt](TECHNICAL_DEBT.md) tracks unresolved limitations and [changelog](CHANGELOG.md) captures completed changes.

## HAM-013 — Operator data refresh

TSK-023 follows `4cb43a1` on `main`. The two pending files in `data/` came from the user. Their original bytes were checked against the local cache and preserved. The separate [data change](CHANGELOG.md) includes the revised examples and [snapshot verification](DEVELOPMENT.md#operator-snapshot-verification). The independent data review confirmed the updated 2025 denominator and the pending 2026 estimate.

On 2026-12-30 the user authorised the three commits for TSK-021–023 and their push to `origin/main` from `9197f5e`. The final checks cover all three changes and the remote branch after the push. Future data refreshes remain with the operator.

## HAM-012 — Calculator help

TSK-022 follows the CLI commit `8fbff33` on `main`. On 2026-12-30 the user specified the repository root for the bilingual help link and authorised committing and pushing all pending changes to `origin/main`. The [web change](CHANGELOG.md) covers the page, shell cache, `VERSION`, documentation and browser tests prepared in parallel. See [help link verification](DEVELOPMENT.md#help-link-verification-on-2026-12-30). The operator's two modified data files are reserved for a separate snapshot commit before the push.

## HAM-011 — Annual inflation

TSK-021 started on 2026-12-29 from a clean `main` at `9197f5e`, matching `origin/main`. The operator CSV and metadata have been tracked since `0ff704a`. The [CLI candidate](CHANGELOG.md) covers `depreciation.py`, `VERSION` (`0.3.1+m0`), regression tests and related documentation. The test and documentation contributions were prepared in parallel and integrated with the CLI.

The [verification record](DEVELOPMENT.md#annual-inflation-verification) covers the 57 passing tests, offline checks and browser refresh. On 2026-12-30 the user authorised committing and pushing all pending changes to `origin/main`, including this CLI update. The calculator help link and the operator's data refresh are separate changes in the same push.

## HAM-010 — Web calculator

TSK-019 and its TSK-020 layout revision began on `main` at `13cf9c5` on 2026-12-28. The only pre-existing local changes were the user's untracked CSV and metadata under `data/`. Both remain outside the candidate. The user approved the calculator and version `0.3.0+m0`. The user authorised one commit and push to `origin/main` for TSK-019 and TSK-020. This approval excludes deployment and the operator data.

The [changelog](CHANGELOG.md) lists the runtime, packaging, test and documentation changes. The worker and manifest, browser tests and architecture records were prepared in parallel and integrated with the page. See [development](DEVELOPMENT.md#web-calculator) for local launch, test results and physical-device verification limits. The operator updates the CSV independently. TSK-020 moves the page, manifest, worker and S̅ icons into [html/](../html/). Local checks cover `/html/` and `/stabila/html/`. The [Pages paths](../README.md#github-pages-paths) assume the project root contains both `html/` and `data/`. Use the new `stabila-pwa` ZIP for this layout. Publishing the CSV and enabling GitHub Pages require separate authorisation. TSK-017 and TSK-018 remain planned for the Python workflow.

## HAM-009 — Stabila documentation

On 2026-12-28 work started on `main` at `0082bc2`, four local commits ahead of `origin/main`. The only pre-existing change was the user's untracked `data/` directory. Keep that CSV and metadata outside the documentation commit.

[TSK-016](ROADMAP.md) covers the README and project documentation. The methodology and decision records were prepared in parallel and checked against the same [annual example](../README.md#annual-stabila-values). See [verification](DEVELOPMENT.md#stabila-example-verification) for the calculation and checks. The user approved the design and requested documentation. The user subsequently approved the documentation commit and a push of all five commits covering TSK-012 through TSK-016 to `origin/main` for this task.

TSK-017 and TSK-018 remain planned. Until implementation, use [the explicit CSV path and local example](../README.md#prepare-a-stabila-input-file). The current CLI version and defaults are unchanged.

## HAM-008 — Git checkpoint

On 2026-12-28 the checkout on `main` at `f1cca2c` was clean before this work. The [changelog](CHANGELOG.md) lists the four changes separately. TSK-012 and TSK-013 cover test consolidation and Git documentation. TSK-014 covers the request timeout and DEB-005 verification. TSK-015 fixes cleanup inventory on filesystems with stale directory listings. All 53 tests and [verification checks](DEVELOPMENT.md#repository-verification) passed. The original snapshots and existing user output are unchanged.

The user authorised local corrections and autonomous verification for this task. The user subsequently approved four local commits covering TSK-012 through TSK-015 for this task only. No push or publication is authorised.

## Packaging history

HAM-001 through HAM-007 describe earlier packaging work. Their paths, permissions and verification results apply only to those copies.

## HAM-001 — Candidate identity and continuity

Project setup, 2026-12-28. The supplied scratch workspace was outside Git. The previous standalone package was preserved. The original candidate was `depreciacion_euro/`; no Git commit, push or publication is authorised. Candidate boundaries: runtime, project docs, cleanup tests/util, reference artifacts and local delivery archive. Source/approval status is derived only from the user's current request and `AGENTS.md`.

## HAM-002 — Previous evidence and no false freshness claim

The supplied reference data and previous Spanish methodology are preserved unchanged. See [DEC-003](decisions/DEC-003/DEC-003.md) and [snapshot guide](../examples/reference/README.md). Historical API verification was performed by the preceding package, not freshly during this adaptation. 2026 was incomplete at that capture.

## HAM-003 — Governance and approval boundaries

The user authorised local preparation of the project and ZIP, not installations, destructive operations, commit or deployment. No approval remains outstanding for archive preparation, and no pending permission has been treated as granted. The ignore request is explicit: `/bin/` is rooted and ignored. `AGENTS.md`, `CLAUDE.md` and the supplied GPL v3 license are preserved from the attachments. New project documentation is written in English. See [DEC-002](decisions/DEC-002/DEC-002.md).

## HAM-004 — Initial ZIP checkpoint

All five candidate tasks completed. The 32 integrated tests, static project checks, Git ignore verification, source-evidence comparison and isolated archive extraction/replay passed. The intended delivery is the versioned source ZIP at `target/dist/depreciacion_euro-1.0.1+m0.zip`, excluding generated directories. That ZIP was prepared outside Git. The open limitations remain documented in TECHNICAL_DEBT.md. Future changes require the applicable approval gates; the next optional user action is to run the CLI with public network access for refreshed data.

## HAM-005 — Historical extension candidate

The user approved the full 1975–present range, 1999 monetary regime transition, retained-value orientation and renamed English entry point `depreciation.py`; the previous ZIP and standalone file are preserved. The historical extension was prepared in `depreciation_project/`, before import into this repository. TSK-006–009 are tracked in ROADMAP.md. Historical provider downloads and parsers have been checked against the public sources. The integrated suite passed 51 tests. A live 1975–1998 run provided all 24 selected-model years; its raw capture was preserved and replayed offline. The prior 2008–2026 data were replayed with retained-value orientation. ECB M3 bridge queries timed out at that stage. See [DEB-005](TECHNICAL_DEBT.md) for the subsequent verification. The version for that delivery was `0.2.0+m0`, explicitly specified by the user and recorded in VERSION and REQ-012. The filename change is disclosed in DEC-005/CHANGELOG. No installations, commits, pushes or deployments are authorised.

## HAM-006 — User-specified version correction

The user explicitly established `0.2.0+m0` as the application version. Earlier assistant-assigned labels were provisional and were not user-approved versions. TSK-010 applies this correction without changing application calculations or source inputs. Prior downloadable artifacts remain preserved.

## HAM-007 — Runtime library layout correction

The user requested `lib/historical_sources.py` for the historical source helper. The importable `lib/` package belongs to runtime code; `util/` still contains development/maintenance tools. TSK-011 was implemented as a corrected local candidate copy in `depreciation_lib_project/`. That layout correction retained `0.2.0+m0` and left calculations unchanged. The previous ZIP remains preserved as a prior revision.
