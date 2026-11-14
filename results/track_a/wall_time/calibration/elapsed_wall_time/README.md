# Elapsed wall-time calibration data

This pilot contains 1,395 records across five selected graph skeletons per task size, nine Track A algorithms and three elapsed-time budgets (0.05, 0.20 and 0.80 seconds). Stochastic methods use three repetitions; the two deterministic methods use five timing repetitions.

The primary clock is `time.perf_counter_ns()`. The pilot supports the use of these three wall-time budgets in the later held-out comparison. Its five skeletons per size are for calibration, not population-wide algorithm ranking. The same calibration skeletons are excluded from the confirmatory comparison.

`raw/` contains the per-size records and metadata. `analysis/` contains clock diagnostics, budget summaries and plots.
