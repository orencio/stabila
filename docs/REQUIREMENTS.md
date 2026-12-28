# Requirements

These requirements are derived from the user's preceding project request, the delivered standalone implementation, and the explicit request to generate the project according to `AGENTS.md` and ignore `bin/`. They distinguish established scope from unapproved work; the current candidate is a local, uncommitted project archive.

| ID | Status | Requirement | Authority / verification |
| --- | --- | --- | --- |
| REQ-001 | approved | Supply a Python CLI for annual equivalent euro amounts (default EUR 1,000 in 2008) with a selectable final year. | Previous user request; CLI tests and `--help`. |
| REQ-002 | approved | Preserve the monetary scenario M3 adjusted divided by euro-area real GDP, with constant velocity, and independent IPCA, GDP/consumption deflator and M3 contrasts; explain each index, source, rationale and exponent. Never claim these scenarios are observed inflation. | Prior methodology and user request; calculation tests and methodology. |
| REQ-003 | approved | Retrieve the relevant BCE/ECB and Eurostat source series, calculate annual rows, output CSV or JSON with annual variation, indices, availability and reproducible metadata; no fabricated data for incomplete years. | Prior user request and implementation; offline and source parser tests. |
| REQ-004 | approved | Provide README, requirements, project documentation, exact source evidence and the CLI package with applicable project/version and verification rules from AGENTS.md. New project documentation and rewritten docstrings are in English. | Current request and supplied AGENTS.md; documentation and archive checks. |
| REQ-005 | approved | Preserve supplied AGENTS.md, CLAUDE.md, GPL v3 LICENSE and existing ignore rules; add root `/bin/`, retain `/tmp/` and `/target/` ignores, and exclude generated directories from the source archive. | Explicit user request and supplied files; byte comparison and Git ignore check. |
| REQ-006 | approved | Maintain reproducible generated-file boundaries, safe reusable cleanup utility, version convention `a.b.c+mN` and the relevant documentation records required by AGENTS.md. | Explicit adoption of AGENTS.md; checks and dry runs. |
| REQ-007 | approved | Deliver a complete local ZIP; retain source and regression tests and the prior captured data snapshot for offline reproduction. Do not commit, push or publish without explicit additional authorization. | User's archive request; archive integrity and offline smoke check. |

## Out of scope and constraints

- No new application features, remote repository creation, commit, publication, deployment, dependency installation or modification of monetary methodology.
- Python 3.10+ and standard library only (existing runtime contract); no persistent database or migrations. The testing runtime is recorded in DEVELOPMENT.md.
- Output/caches are generated artifacts under the repository root's `target/` and `tmp/` by default; explicit output/cache flags retain their functionality, including the reference snapshot. The previous default paths are documented as a packaging/layout change.
- The captured snapshot is reference evidence, not a current data feed. 2026 was incomplete at capture. Future refreshes are subject to API availability and revisions.
