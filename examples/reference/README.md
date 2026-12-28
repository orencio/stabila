# Historical reference capture

All files in `cache/` and `depreciacion_2008_2026.csv` plus its metadata are unchanged from the standalone package delivered before this project was initialised. The source data were retrieved on 28 December 2026. 2008–2025 were complete; 2026 was pending with ten M3 monthly observations at capture. Historic metadata records standalone version `1.0.0` and old `ejemplo/cache` paths, which are preserved as provenance and not an instruction to write there.

This directory is intentionally tracked reference material, not the project's default runtime cache. Replay it without network access from the project root:

```bash
python depreciacion.py --anio-fin 2026 --offline --cache-dir examples/reference/cache --salida target/reference.csv
```

The numerical CSV should reproduce the earlier output exactly for the same amount, model and options. New metadata will contain the current project version, retrieval provenance and paths. Compare only the generated CSV, not the time-dependent metadata.

Original inputs were retrieved via the ECB and Eurostat public statistical APIs; their exact URLs, checksums and retrieval times remain in the sidecars. The calculation is the project's own monetary scenario, not published official inflation. Credit the original data providers if redistributing the snapshot; source licensing is not altered by the software's supplied GPL v3 `LICENSE`.
