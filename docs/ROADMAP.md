# Roadmap

TSK-001 through TSK-011 record the earlier standalone and ZIP deliveries. For the current Git checkpoint see [HAM-012](HANDOUT.md#ham-012--calculator-help). The historical extension established the `0.2.0+m0` baseline under [REQ-012](REQUIREMENTS.md).

| ID | Priority | Effort | Task | Dependencies | State | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| TSK-001 | high | low | Inspect existing package and supplied project instructions; record requirements. | none | complete | REQUIREMENTS.md, checked original source attachments. |
| TSK-002 | high | medium | Adapt CLI/version, maintain runtime and regression tests, generated output boundaries. | TSK-001 | complete | 18 runtime tests, CLI help/version, byte-identical offline replay. |
| TSK-003 | high | medium | Translate/migrate methodology to English; preserve the original Spanish evidence. | TSK-001 | complete | English methodology and exact prior MD/PDF evidence, reviewed source series. |
| TSK-004 | high | medium | Implement guarded reusable cleanup utility and tests. | TSK-001 | complete | 14 cleanup tests and real-project dry runs; no project deletion. |
| TSK-005 | high | medium | Integrate authoritative project docs, decisions, checks, release and verify ZIP. | TSK-002, TSK-003, TSK-004 | complete | 32 integrated tests, static checks, isolated ZIP build/extraction and byte-identical offline replay. |
| TSK-006 | high | high | Implement historical data source adapters and coverage validation. | TSK-001 | complete | 11 source adapter tests; all six historical sources checked live (HTTP 200). |
| TSK-007 | high | high | Implement chained monetary models and new entry point. | TSK-006 | complete | 26 runtime tests; historical live run; bridge synthetic checks; ECB live bridge timeouts (DEB-005). |
| TSK-008 | high | medium | Update methodology and README with historical regimes. | TSK-006, TSK-007 | complete | English README/methodology, exact queries and availability. |
| TSK-009 | high | medium | Integrate tests, governance, and complete source archive. | TSK-006, TSK-007, TSK-008 | complete | 51 integrated tests, both offline reference replays and source ZIP preflight. |
| TSK-010 | high | low | Apply user-specified version 0.2.0+m0 to source, documentation, generated reference metadata and ZIP. | TSK-009 | complete | CLI, 51 tests, exact replay CSV comparison, corrected reference metadata and versioned archive checks. |
| TSK-011 | high | low | Relocate historical source helper into `lib/`, update imports, documentation and ZIP. | TSK-010 | complete | Adapter SHA-256 unchanged, 51 tests passed, both offline replays byte-identical; package contents verified. |
| TSK-012 | high | medium | Consolidate legacy CLI coverage under the current module name. | TSK-011 | complete | All 18 legacy cases mapped to current tests. The 26 focused tests passed before TSK-014. |
| TSK-013 | medium | low | Separate Git development instructions from ZIP history. | TSK-011 | complete | [HAM-008](HANDOUT.md#ham-008--git-checkpoint), project verifier and Git checks. |
| TSK-014 | high | medium | Allow 60 seconds per request by default and verify the ECB overlap. | TSK-007 | complete | [Live check and replay](DEVELOPMENT.md#ecb-bridge-verification), default and override regression, DEB-005 resolved. |
| TSK-015 | medium | medium | Reopen the pinned workspace for an up-to-date inventory at sealing. | TSK-004 | complete | Five failures reproduced before correction. All 15 cleanup tests passed after correction. |
| TSK-016 | high | medium | Document the Stabila definition, annual examples and data workflow. | TSK-014 | complete | [DEC-006](decisions/DEC-006/DEC-006.md), [DEC-007](decisions/DEC-007/DEC-007.md), [example verification](DEVELOPMENT.md#stabila-example-verification). |
| TSK-017 | high | medium | Make `data/depreciation.csv` the default CSV destination under REQ-017. | TSK-016 | planned | Verify explicit paths, metadata placement, JSON and cache compatibility. Document the default path change before release. |
| TSK-018 | high | high | Implement the annual conversion library, CLI and derived table under REQ-014–016 and REQ-018. | TSK-016 | planned | Test the anchor, both directions, different download bases, missing indices and comparisons using the [reference values](../README.md#annual-stabila-values). |
| TSK-019 | high | high | Deliver the responsive, bilingual EUR ↔ STB ↔ EUR PWA with network-first CSV refresh. | TSK-016 | complete | [DEC-008](decisions/DEC-008/DEC-008.md), [browser verification](DEVELOPMENT.md#web-calculator) and [tests](../tests/test_web.py). |
| TSK-020 | high | medium | Move the complete PWA into `html/` while retaining the operator CSV in `data/`. | TSK-019 | complete | [REQ-022](REQUIREMENTS.md#approved-web-calculator), [DEC-009](decisions/DEC-009/DEC-009.md), [preview and Pages path checks](DEVELOPMENT.md#web-calculator), archive layout checks. |
| TSK-021 | high | medium | Report year-over-year inflation for the selected model while preserving the retained-value output. | TSK-007 | complete | [REQ-023](REQUIREMENTS.md#annual-inflation), [calculations and CLI tests](../tests/test_depreciation.py), [offline replays and web compatibility](DEVELOPMENT.md#annual-inflation-verification). |
| TSK-022 | medium | low | Add a localised repository link for calculation details in the help dialog. | TSK-020 | complete | [REQ-024](REQUIREMENTS.md#calculator-help), [browser checks](DEVELOPMENT.md#help-link-verification-on-2026-12-30). |
