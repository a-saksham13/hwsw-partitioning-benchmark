# Candidate wall-time budget selection

**Decision:** Freeze the following primary wall-time budgets for the Track A confirmatory study:

- `0.05` seconds
- `0.20` seconds
- `0.80` seconds

Use the same three budgets for task sizes 12, 40 and 100. Do not add a fourth budget or retune these values after inspecting confirmatory results.

## Basis for decision

The revised pilot completed 1,395 successful records and validated the `time.perf_counter_ns` wall clock on the Windows 11 host. Deadline overshoot was small at the 95th percentile relative to the budgets. The three budgets provide short, intermediate and longer search windows; the 800 ms condition continues to show useful quality improvements on larger graphs without claiming convergence.

The 12-task set reaches proven optima quickly for most methods, making it useful for time-to-optimum analysis. The 40- and 100-task sets show meaningful differences in objective quality and algorithm ranks across budgets.

## Confirmatory design

Per task size:

- 180 held-out instances (exclude the 45 pilot-associated instances before execution)
- 7 stochastic algorithms × 30 repetitions
- 2 deterministic algorithms × 5 timing repetitions
- 3 frozen wall-time budgets
- 118,800 expected records

Across all task sizes: 356,400 expected records.

The nominal all-runs-at-deadline upper bound is 11.55 hours per task size and 34.65 hours total, excluding startup and output overhead. Execute one task size at a time on the same machine, serially and otherwise idle.

## Reporting rules

- Treat `perf_counter_ns` elapsed wall time as the primary budget and metric.
- Report `process_time_ns` only as a coarse secondary diagnostic on the current Windows host; its observed values are quantized in 15.625 ms steps and can be zero on short runs.
- Report deadline overshoot; do not discard over-budget runs.
- Treat the five-graph-skeleton pilot as calibration evidence only. Use the 20 held-out skeletons per task size for confirmatory cluster-aware inference.
- For n=12, preserve the exact-reference file path and SHA-256 in experiment metadata. The pilot's recorded reference values and instance hashes were independently verified against the packaged expanded reference file.
