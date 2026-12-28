# Project handoff

Start with [README](../README.md) for user-facing instructions, [requirements](REQUIREMENTS.md) for approved scope and [decision index](DECISIONS.md) for rationale. [Methodology](METHODOLOGY.md) explains the calculation and [development](DEVELOPMENT.md) records toolchains and exact verification. [Roadmap](ROADMAP.md) tracks work; [technical debt](TECHNICAL_DEBT.md) tracks unresolved limitations and [changelog](CHANGELOG.md) captures completed changes.

## HAM-001 — Candidate identity and continuity

Project setup, 2026-12-28. No prior Git working tree or branch existed in the supplied scratch workspace, and the previous standalone package remains unchanged outside this candidate. New candidate `depreciacion_euro/`; no Git commit, push or publication is authorised. Candidate boundaries: runtime, project docs, cleanup tests/util, reference artifacts and local delivery archive. Source/approval status is derived only from the user's current request and `AGENTS.md`.

## HAM-002 — Previous evidence and no false freshness claim

The supplied reference data and previous Spanish methodology are preserved unchanged. See [DEC-003](decisions/DEC-003/DEC-003.md) and [snapshot guide](../examples/reference/README.md). Historical API verification was performed by the preceding package, not freshly during this adaptation. 2026 was incomplete at that capture.

## HAM-003 — Governance and approval boundaries

The user authorised local preparation of the project and ZIP, not installations, destructive operations, commit or deployment. No approval remains outstanding for archive preparation, and no pending permission has been treated as granted. The ignore request is explicit: `/bin/` is rooted and ignored. `AGENTS.md`, `CLAUDE.md` and the supplied GPL v3 license are preserved from the attachments. New project documentation is written in English. See [DEC-002](decisions/DEC-002/DEC-002.md).

## HAM-004 — Current checkpoint

All five candidate tasks completed. The 32 integrated tests, static project checks, Git ignore verification, source-evidence comparison and isolated archive extraction/replay passed. The intended delivery is the versioned source ZIP at `target/dist/depreciacion_euro-1.0.1+m0.zip`, excluding generated directories. No branch/base commit applies. The open limitations remain documented in TECHNICAL_DEBT.md. Future changes require the applicable approval gates; the next optional user action is to run the CLI with public network access for refreshed data.
