# Earlier twelve-task exploratory data

This directory contains the run-level records from an early Track A study using 90 frozen twelve-task instances. The instances represent ten independent task-graph skeletons, each evaluated under nine paired communication/area settings.

The study compared five algorithms at 120 and 300 objective evaluations. Stochastic methods used 30 repetitions; the deterministic Greedy method was recorded once. The archive contains 21,780 run records and 4,542,750 objective evaluations.

Files include the canonical JSONL run records, convergence checkpoints, a flattened CSV export, summary tables, experiment metadata and per-family metadata files. The related summaries and plots are in the sibling `analysis/` directory.

These data are exploratory and cover only twelve-task Track A graphs. They are not the final expanded-suite comparison, a wall-time benchmark, or an end-to-end scheduling study.
