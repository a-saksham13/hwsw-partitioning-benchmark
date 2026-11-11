# Process CPU-time budgeting

## Purpose

The benchmark runner supports an optional process-CPU-time budget in addition to the primary objective-evaluation budget. This mode limits the CPU time consumed by the Python process, rather than elapsed time on the clock. It is implemented as a separate experiment protocol because evaluation counts and CPU time measure different forms of computational effort.

The primary clock is `time.process_time_ns()`. It measures process CPU time and excludes time spent sleeping or waiting while the process is not scheduled. The runner checks the clock before each objective-evaluator call. This is a cooperative deadline, not forced pre-emption: a call or algorithm operation already underway may finish after the deadline. The measured overshoot is recorded.

The evaluation-budget protocol is unchanged and its results must not be pooled with CPU-time or wall-time runs.

## Calibration pilot

The included pilot evaluated three requested CPU-time budgets: 0.01, 0.05, and 0.20 seconds. It selected five graph skeletons per task size (one from each graph family) across 12-, 40-, and 100-task instances. Nine algorithms were included, with three stochastic repetitions and repeated observations for deterministic methods.

| Pilot quantity | Result |
|---|---:|
| Total run records | 1,215 |
| Selected instances | 15 |
| Records per task size | 405 |
| Zero measured CPU-time records | 124 |
| Observed positive clock step | approximately 15.625 ms |

On the recorded Windows 11 environment, `process_time()` advanced in relatively coarse steps of about 15.625 ms. Some 10 ms and 50 ms deadlines were therefore poorly resolved, and 124 records reported zero measured CPU time. This is an environment-specific observation, not a universal property of Python or Windows.

The pilot is useful for identifying timing limitations and checking the runner's behavior. Its small number of independent graph skeletons does not support population-wide algorithm rankings or confirmatory claims.

## Recorded measurements

Time-budget run records retain the primary CPU time, wall time, objective-evaluation count, throughput diagnostics, stop reason, and deadline overshoot. The experiment metadata record Python and operating-system details and clock diagnostics. Wall time is retained even when process CPU time is the enforced budget so the difference between CPU consumption and elapsed duration can be examined.

## Data and analysis

The raw archive is [`results/raw_archives/process_cpu_time_pilot.zip`](../results/raw_archives/process_cpu_time_pilot.zip). Extracted JSONL records and the analysis bundle are under [`results/time_budget_pilots/cpu_time/`](../results/time_budget_pilots/cpu_time/). The pilot plots are in [`figures/cpu_time_pilot/`](../figures/cpu_time_pilot/).

A time-analysis command can summarize an extracted run file:

```bash
hwswbench-analyze-time \
  results/time_budget_pilots/cpu_time/raw/task_100/run_results.jsonl \
  --output-dir /tmp/cpu-time-analysis
```

The process-CPU-time pilot is calibration evidence only. A larger held-out confirmatory CPU-time comparison is not included in this repository.
