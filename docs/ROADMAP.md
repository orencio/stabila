# Roadmap

Candidate: initialize the documented source project and local ZIP from the prior standalone package. No source Git repository existed at inspection; no branch/base commit applies. Work stays in the new `depreciacion_euro/` candidate.

| ID | Priority | Effort | Task | Dependencies | State | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| TSK-001 | high | low | Inspect existing package and supplied project instructions; record requirements. | none | complete | REQUIREMENTS.md, checked original source attachments. |
| TSK-002 | high | medium | Adapt CLI/version, maintain runtime and regression tests, generated output boundaries. | TSK-001 | complete | 18 runtime tests, CLI help/version, byte-identical offline replay. |
| TSK-003 | high | medium | Translate/migrate methodology to English; preserve the original Spanish evidence. | TSK-001 | complete | English methodology and exact prior MD/PDF evidence, reviewed source series. |
| TSK-004 | high | medium | Implement guarded reusable cleanup utility and tests. | TSK-001 | complete | 14 cleanup tests and real-project dry runs; no project deletion. |
| TSK-005 | high | medium | Integrate authoritative project docs, decisions, checks, release and verify ZIP. | TSK-002, TSK-003, TSK-004 | complete | 32 integrated tests, static checks, isolated ZIP build/extraction and byte-identical offline replay. |
