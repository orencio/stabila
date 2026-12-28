# Changelog

## 1.0.1+m0 — 2026-12-28 (local project candidate, not published)

- **TSK-001 / REQ-004, REQ-005:** Initialise the source project from the preceding standalone package; retain supplied AGENTS.md, CLAUDE.md and GPL v3 LICENSE verbatim; preserve existing ignore rules and add `/bin/` plus legacy runtime cache exclusion.
- **TSK-002 / REQ-001–003, REQ-006:** Keep all monetary models, source-series identifiers, CLI option/field names and CSV/JSON calculation logic. Use `VERSION` as the authoritative version (`1.0.1+m0`), with root-relative default generated paths `target/depreciacion.{csv,json}` and `tmp/cache_depreciacion/`. **Compatibility-visible change:** explicit paths still work; old default cache/output paths are not migrated. See DEC-002. Add regressions for version, default paths, explicit relative paths and user-agent version.
- **TSK-003 / REQ-002, REQ-004, REQ-007:** Provide English methodology, source filters, model exponents and limitations; preserve original Spanish methodology and captured raw data/example table unchanged for provenance. See DEC-001, DEC-003.
- **TSK-004 / REQ-006:** Add opt-in, conservative POSIX cleanup utility with dry-run, scope selection, ownership/manifest checks, cooperative locking, Git checks, distribution opt-in and isolated regression tests. Existing unmarked runtime artifacts are intentionally preserved.
- **TSK-005 / REQ-004, REQ-007:** Add README, architecture, development, requirements, decision records/index, roadmap, handoff, debt, archive builder and static verifier; verify the offline reference reproduction and local source ZIP. No commit, push or deployment requested.
