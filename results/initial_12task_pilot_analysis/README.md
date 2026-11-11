# Initial 12-task pilot analysis

This directory contains the derived analysis for the early 12-task pilot. The source run records are in [`../initial_12task_pilot/`](../initial_12task_pilot/).

The pilot contains 90 frozen instances formed from five graph families, two independent graph replicates per family, and nine paired communication/area variants per graph skeleton. It contains 21,780 run records from five algorithms and two objective-evaluation budgets. The independent inferential sample is ten graph skeletons, not 90 independent graphs.

## Main artifacts

- `analysis_report.json`: machine-readable analysis summary and settings.
- `ANALYSIS_NOTES.md`: statistical methods, interpretation limits, and selected numerical results.
- `average_ranks.csv`: average algorithm ranks across the evaluated conditions.
- `performance_profiles.csv`: fraction of instances within a performance ratio of the best observed method.
- `exact_optimality_gaps.csv`: gaps to exhaustive references for these small instances.
- `pairwise_wilcoxon_tests.csv` and `friedman_tests.csv`: pilot-level inferential outputs.
- `budget_effects.csv`, `stability_summary.csv`, and `feature_correlations_exploratory.csv`: additional descriptive analyses.
- PNG figures: performance profiles, exact gaps, convergence, stability, and descriptive ranks by profile/family.

This is an early pilot with only two independent graph skeletons per family. It is not the confirmatory nine-algorithm comparison and should not be used to claim performance on 40-task or 100-task instances.

## Selected figures

![Performance profiles](performance_profiles.png)

![Exact optimality gaps](exact_optimality_gaps.png)

![Convergence progress](convergence_progress.png)

![Stability by budget](stability_by_budget.png)
