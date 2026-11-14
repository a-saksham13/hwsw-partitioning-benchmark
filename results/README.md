# Experimental results

This folder preserves run-level records and derived analyses. Raw archives are kept separately from summaries so that the exact run data remain available and the analysis outputs can be regenerated or independently checked.

## Track A

- [`track_a/early_pilot/`](track_a/early_pilot/): an earlier exploratory twelve-task study and its derived analysis.
- [`track_a/evaluation_budget/`](track_a/evaluation_budget/README.md): raw evaluation-count archives for the nine-variant portfolio comparison and the consolidated held-out analysis.
- [`track_a/wall_time/calibration/`](track_a/wall_time/calibration/README.md): process CPU-time and elapsed wall-time calibration pilots.
- [`track_a/wall_time/confirmatory/`](track_a/wall_time/confirmatory/README.md): the final elapsed wall-time study, split into three task-size archives, plus its statistical analysis.

The early pilot and the three evaluation-budget archive groups are distinct study datasets. They should not be combined as if they used a single algorithm portfolio and experimental protocol.

## Track B

[`track_b/evaluation_budget/`](track_b/evaluation_budget/README.md) contains the full 43,680-record scheduling benchmark archive and the compact analysis outputs.

## Record formats

JSONL files contain one record per algorithm run. Experiment metadata describe the frozen instances, algorithms, budgets, random seeds, repetition policy and environment. CSV files are derived summaries. A summary table is not a substitute for the raw records.

## Validation records

Software smoke tests and exact-reference smoke checks are separated under [`../validation/`](../validation/README.md). They are not counted as confirmatory research observations.
