# Process-CPU-time pilot analysis

This folder contains integrity checks and descriptive summaries for the 1,215-record process-CPU-time pilot. `batch_validation.csv` checks completeness and feasibility; `algorithm_budget_summary.csv` reports objective, rank, evaluation throughput, CPU/wall time, and stopping behaviour; `mean_ranks_and_relative_gaps.csv` gives descriptive ranks and relative gaps; `n12_exact_optimality.csv` reports exact-reference observations for selected 12-task cases.

The plots under this folder show mean ranks for five selected instances per size. Because effective process-time increments were 15.625 ms on the recorded host, very short budget comparisons are subject to timer quantization. These figures are diagnostic only.
