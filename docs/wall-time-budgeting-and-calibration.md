# Elapsed wall-time budgeting and calibration

## Why wall time is a separate mode

Elapsed wall time includes operating-system scheduling, pre-emption, background activity, and waiting. Process CPU time measures the CPU time consumed by the process. The two clocks answer different questions and are not interchangeable.

The runner's wall-time mode uses `time.perf_counter_ns()` as its primary clock. Python documents `perf_counter` as a high-resolution performance counter that includes elapsed time during sleep; the nanosecond API avoids float precision loss. Process CPU time is recorded as a secondary diagnostic. See the [Python time documentation](https://docs.python.org/3/library/time.html).

The runner checks the selected clock before each objective-evaluator call. This is a cooperative deadline, not operating-system pre-emption. A call or algorithm operation already in progress can finish after the deadline, so deadline overshoot is recorded. If initialization consumes the full time allowance before the first evaluator call, a feasible all-software assignment is retained as a fallback incumbent and the fallback is recorded.

Wall-time, process-CPU-time, and objective-evaluation budgets are separate protocols. Their runs must not be pooled as if they represented the same computational budget.

## Wall-time calibration pilot

The included wall-time pilot used requested budgets of 0.05, 0.20, and 0.80 seconds. It selected five balanced/moderate instances per task size, one for each graph family, at 12, 40, and 100 tasks. Seven stochastic methods were run three times per condition; two deterministic methods were repeated five times for timing observations.

| Pilot quantity | Result |
|---|---:|
| Total run records | 1,395 |
| Selected instances | 15 |
| Records per task size | 465 |
| Observed positive `perf_counter_ns()` step | 100 ns |
| Maximum overshoot, 12 tasks | 14.81 ms |
| Maximum overshoot, 40 tasks | 6.97 ms |
| Maximum overshoot, 100 tasks | 3.01 ms |

The pilot supports the use of a high-resolution elapsed-time clock on the recorded host. It also demonstrates that the deadline is cooperative and that overshoot depends on problem size and execution behavior. These measurements describe one Windows 11 / Python environment and should not be generalized to other machines.

The budgets 0.05, 0.20, and 0.80 seconds were identified as candidate values for a future held-out study. They are calibration points, not confirmatory budgets selected by a completed population-level experiment.

## Exclusions and study design

The five selected graph skeletons per task size, together with all nine paired communication/area variants for each skeleton, are listed in the `wall_time_confirmatory_exclusions_n*.txt` files. Those skeletons are excluded from any future confirmatory comparison. The remaining expanded suite contains 20 independent graph skeletons per size.

The pilot contains too few independent skeletons for population-wide ranking claims. **No confirmatory wall-time comparison is included in this repository.**

## Reproducibility artifacts

- Raw ZIP archive: [`results/raw_archives/elapsed_wall_time_pilot.zip`](../results/raw_archives/elapsed_wall_time_pilot.zip).
- Extracted run records and metadata: [`results/time_budget_pilots/wall_time/`](../results/time_budget_pilots/wall_time/).
- Calibration figures: [`figures/wall_time_pilot/`](../figures/wall_time_pilot/).
- Pilot instance list: [`wall_time_pilot_instances.txt`](wall_time_pilot_instances.txt).
- Future-study exclusion lists: [`wall_time_confirmatory_exclusions_n12.txt`](wall_time_confirmatory_exclusions_n12.txt), [`wall_time_confirmatory_exclusions_n40.txt`](wall_time_confirmatory_exclusions_n40.txt), and [`wall_time_confirmatory_exclusions_n100.txt`](wall_time_confirmatory_exclusions_n100.txt).

The time-analysis command can summarize an extracted run file:

```bash
hwswbench-analyze-time \
  results/time_budget_pilots/wall_time/raw/task_100/run_results.jsonl \
  --output-dir /tmp/wall-time-analysis
```
