# Track B smoke-test analysis

Validated **400** records across **40** instances.
Algorithms: list_scheduling, heft, genetic_algorithm, tabu_search.
Evaluation budgets: 10, 30.

## Methodology

The two constructive baselines (List Scheduling and HEFT-inspired) are run once per instance. Their one-pass results are reused as budget-independent reference baselines in each search-budget comparison. GA and Tabu Search are repeated with paired instance/run seeds at each evaluation budget.

The four communication/area variants within a graph skeleton are paired conditions. They are first summarized within skeleton; the independent statistical unit is the graph skeleton, not the individual profile instance.

Per-instance stochastic results use the median across runs. Relative gaps are measured against the best observed algorithm on that instance and budget. Exact optimality gaps are reported only for the six-task subset with exhaustive references.

Pairwise Wilcoxon signed-rank tests use skeleton-level paired values. Holm adjustment is global across all pairwise comparisons in this analysis.

## Overall tests

| Tasks | Budget | Friedman p | Kendall W |
|---:|---:|---:|---:|
| 12 | 10 | 1 | 0.000 |
| 12 | 30 | 1 | 0.000 |
| 20 | 10 | 1 | 0.000 |
| 20 | 30 | 1 | 0.000 |

## Algorithm summary

See `algorithm_rank_and_gap_summary.csv` for cluster-level mean ranks, relative gaps and bootstrap confidence intervals.

## Validation

See `record_validation.csv` and `analysis_metadata.json` for completeness and integrity counts.

## Interpretation cautions

- List Scheduling and HEFT are one-pass constructive baselines, not given the same search-evaluation budget as GA/Tabu.
- The exact references cover only six-task instances.
- Track B results must not be numerically compared with Track A additive-cost objectives.
- This synthetic benchmark is tied to the stated CPU/FPGA model; it does not model a contended DMA/bus resource.
