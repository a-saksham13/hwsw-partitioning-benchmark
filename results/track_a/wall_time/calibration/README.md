# Track A timing calibration

This folder preserves two exploratory timing studies: process CPU-time calibration and elapsed wall-time calibration. They use different clocks and must not be combined as a single time-limited experiment.

The process CPU-time measurements were too coarse on the recorded Windows host for short limits. The later calibration uses `perf_counter_ns()` as the primary elapsed-time clock and selected 0.05, 0.20 and 0.80 seconds for the confirmatory wall-time comparison.

Each timing study contains its raw records, metadata and derived diagnostics. The original compressed source archives are preserved in `raw_archives/`.
