# Track B scheduling experiment

This directory contains the complete **43,680-record** Track B experiment and derived analysis. The raw archive is in `raw_archives/`; the extracted summary tables are in `analysis/`; and the original compact export is preserved in `analysis_archives/`.

The frozen suite contains 240 instances and 60 independent graph skeletons, with four paired communication/FPGA-area variants per skeleton. GA and Tabu Search use 30 repetitions at each of three candidate-evaluation budgets (100, 500 and 2,000). List Scheduling and HEFT are one-pass methods recorded once per instance; their outputs are reused as budget-independent baselines in the budget-stratified comparisons.

Tabu Search has the best descriptive mean rank on twelve- and twenty-task instances. GA and Tabu Search tie descriptively on six-task instances. The cluster-aware omnibus tests detect overall algorithm differences, but none of the 54 pairwise comparisons survives the global Holm correction.

![Track B mean algorithm ranks across task sizes and budgets](../../../figures/track_b/track_b_mean_rank_heatmap.png)

![Track B median runtime by algorithm and task size](../../../figures/track_b/track_b_runtime_by_budget.png)

The inferential unit is the graph skeleton, not the 240 paired profile instances. All objective values here are makespans and are not numerically comparable with Track A's additive-cost objective.
