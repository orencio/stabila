# Technical debt

| ID | Status | Debt / limitation | Impact | Exit criterion |
| --- | --- | --- | --- | --- |
| DEB-001 | open | No live CPI basket independent of institutional price inputs; monetary model assumes constant velocity. | Cannot provide a single observed “true” domestic inflation number. | Define and authorise a comparable basket, verified historical market prices, weights and quality adjustments, then add a separately validated model. |
| DEB-002 | open | No configured external formatter, linter or static type-checker; Python minimum version and non-Linux platforms have not all been exercised. | Static and cross-platform coverage limited. | Select tools/runtimes, request approval for any required installs, document commands and add verification. |
| DEB-003 | open | Generated application cache/output are not marked as utility-owned disposable workspaces. | Guarded cleanup will not remove ordinary CLI output, avoiding uncertain or concurrent data deletion. | Introduce and approve cooperative ownership/locking of application-generated resources, verify concurrency and migration of any existing local layout. |
| DEB-004 | open | Source cache and output/metadata files are not transactional as a multi-file unit. | Concurrent writers can contend or leave incomplete companion files on I/O failure. | Approve stronger transactional/locking design; add race and recovery tests. Until then use distinct paths per run. |
| DEB-005 | open | The archive creation candidate repeats offline validation of a prior real capture, not a fresh public API retrieval. | Latest data availability and remote API changes are not certified by the current candidate. | Run an authorised refreshed retrieval against public sources and inspect current flags, coverage and metadata. |
