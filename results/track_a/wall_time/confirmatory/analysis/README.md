# Track A wall-time analysis outputs

This directory contains the validated summaries and figures for the final Track A elapsed wall-time comparison. The full run-level JSONL records and experiment metadata are included in the sibling `../raw_archives/` directory as three task-size ZIP files.

Start with [`ANALYSIS_REPORT.md`](ANALYSIS_REPORT.md) for the experimental design, statistical method, headline findings, timing diagnostics and limitations.

Key tables include `algorithm_rank_and_gap_summary.csv`, `cluster_aware_friedman_tests.csv`, `pairwise_cluster_rank_tests_holm.csv`, `cluster_bootstrap_confidence_intervals.csv`, `n12_exact_optimality_summary.csv`, `n12_time_to_target_summary.csv` and `timing_and_throughput_summary.csv`. `flagged_host_pause_records.csv` preserves the two extreme timing observations; they are not removed from the raw data.

The three task-size archives are the authoritative run-level evidence. Per-run compact CSVs in this directory are derived analysis files.
