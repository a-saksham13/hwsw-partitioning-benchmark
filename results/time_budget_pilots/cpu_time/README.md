# Process-CPU-time pilot

This pilot contains 1,215 run records (405 per task size) across five selected graph instances per size, nine algorithms, three process-CPU-time budgets (0.01, 0.05, 0.20 seconds), and three stochastic repetitions. The deterministic methods are run once. All records succeeded, all final assignments were feasible, and there were no duplicate run keys.

The recorded environment was Windows 11 / CPython 3.14.4 on an Intel Family 6 Model 154 host. The observed `process_time()` values advanced in 15.625 ms steps. There were 124 zero-CPU-time records, including short-running methods with nonzero evaluator counts. This means the short process-time limits could not be measured reliably on that host. The study therefore does not establish equal CPU-time performance.

The data were retained as a clock-diagnostic pilot. The later elapsed wall-time calibration uses `perf_counter_ns()` as a distinct timing mode and is stored separately.

- [`raw/`](raw/) contains the per-size JSONL records and experiment metadata.
- [`analysis/`](analysis/) contains batch validation, timing summaries, and descriptive rank plots.
