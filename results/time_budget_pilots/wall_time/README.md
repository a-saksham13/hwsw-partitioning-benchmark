# Elapsed wall-time calibration pilot

This pilot contains 1,395 records (465 per task size) across five selected graph instances per size, nine algorithms, three elapsed-time budgets (0.05, 0.20, 0.80 seconds), and three stochastic repetitions. The two deterministic methods use five timing repetitions. All records succeeded; final assignments were feasible; no duplicate run keys or safety-cap hits were recorded.

The primary clock was `time.perf_counter_ns()`. Its observed positive increments were 100 ns. The maximum measured deadline overshoot was 14.81 ms for 12-task instances, 6.97 ms for 40-task instances, and 3.01 ms for 100-task instances. Process CPU time remained coarse on the same Windows host and is retained only as a secondary diagnostic.

The pilot selected 0.05, 0.20, and 0.80 seconds as candidate budgets for a future confirmatory experiment. Its five graph skeletons per size support timing calibration, not population-wide algorithm rankings. The full held-out confirmatory wall-time experiment has not been run.

- [`raw/`](raw/) contains per-size JSONL records and metadata.
- [`analysis/`](analysis/) contains validation, summaries, clock diagnostics, figures, and the candidate budget rationale.
