# Historical reference capture

All files in `cache/` and `depreciacion_2008_2026.csv` plus its metadata are unchanged from the standalone package delivered before this project was initialised. The source data were retrieved on 28 December 2026. 2008–2025 were complete; 2026 was pending with ten M3 monthly observations at capture. Historic metadata records standalone version `1.0.0` and old `ejemplo/cache` paths, which are preserved as provenance and not an instruction to write there.

This directory is intentionally tracked reference material, not the project's default runtime cache. Replay it without network access from the project root:

```bash
python depreciation.py --base-year 2008 --end-year 2026 --offline --cache-dir examples/reference/cache --output target/reference.csv
```

The raw data and cost-factor inputs are unchanged. The current CLI uses the inverse cost factor (retained value) and English/additional output columns, so its CSV is intentionally not byte-identical to the former replacement-cost table. The previous table is evidence, not the current output schema. This cache has no independent national WDI CPI response or pre-1999 data; a non-strict modern offline replay permits unavailable optional comparisons. New metadata records actual source availability and current version.

Original inputs were retrieved via the ECB and Eurostat public statistical APIs; their exact URLs, checksums and retrieval times remain in the sidecars. The calculation is the project's own monetary scenario, not published official inflation. Credit the original data providers if redistributing the snapshot; source licensing is not altered by the software's supplied GPL v3 `LICENSE`.
