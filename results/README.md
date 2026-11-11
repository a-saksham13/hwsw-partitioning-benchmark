# Experimental results and archives

This directory contains raw run records, source archives, and derived pilot analyses. The main evaluation-budget results are summarized in [`../reports/evaluation-budget-study-report.md`](../reports/evaluation-budget-study-report.md).

| Folder | Contents |
|---|---|
| [`raw_archives/`](raw_archives/README.md) | Five original ZIP archives: three evaluation-budget archives and two timing-pilot archives. |
| [`initial_12task_pilot/`](initial_12task_pilot/README.md) | Raw records and metadata for the 90-instance early pilot (21,780 runs). |
| `initial_12task_pilot_analysis/` | Derived tables, statistical output, and figures for that pilot. |
| [`development_smoke_test/`](development_smoke_test/README.md) | A 52-record software integration check; not research evidence. |
| `smoke_test_analysis/` | Derived checks for the smoke subset; not a confirmatory study. |
| [`time_budget_pilots/`](time_budget_pilots/README.md) | Extracted process-CPU-time and elapsed wall-time pilot runs and analysis. |

The raw archives are retained in the repository so the main comparison and timing pilots can be audited without relying on external downloads. Checksums and record counts are in [`../metadata/archive_manifest.csv`](../metadata/archive_manifest.csv).
