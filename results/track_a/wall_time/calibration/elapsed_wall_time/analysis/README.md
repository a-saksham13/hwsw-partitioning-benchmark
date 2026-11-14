# Elapsed wall-time pilot analysis

This folder contains integrity checks, clock diagnostics, deadline-overshoot summaries, algorithm summaries, and descriptive plots for the 1,395-record wall-time calibration pilot.

Important files include `batch_validation.csv`, `algorithm_budget_summary.csv`, `mean_ranks.csv`, `deadline_behavior.csv`, `process_cpu_clock_diagnostics.csv`, `n12_exact_optimality.csv`, and `n12_reference_crosscheck.csv`. `wall_time_budget_selection.md` explains why 0.05, 0.20, and 0.80 seconds were retained as candidate budgets for a future held-out study.

The mean-rank plots average within the five selected graph skeletons per task size. They are not significance tests and do not establish general algorithm rankings. The confirmatory wall-time experiment remains unrun.
