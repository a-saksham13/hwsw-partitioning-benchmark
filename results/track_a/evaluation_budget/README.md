# Track A evaluation-budget results

This directory contains three related raw-data groups and the consolidated evaluation-count analysis. The archives contain 286,200 records in total: the original five-algorithm comparison (163,350), three local-search additions (82,350), and the diversified Tabu Search comparison (40,500). These groups have different portfolio compositions and experiment histories, so their designs remain identifiable in the archive and analysis metadata.

`analysis/` contains the nine-variant held-out comparison, integrity checks, cluster-level summaries, statistical tests, exact-reference results and Tabu Search comparisons. `analysis_archives/` preserves the compact source analysis exports.

The inferential unit for the final held-out comparisons is the independent graph skeleton. The nine communication/area conditions derived from a skeleton are paired observations.

![Track A evaluation-budget mean ranks for twelve-task instances](../../../figures/track_a/evaluation_budget/01_mean_ranks_n12.png)

![Track A evaluation-budget mean ranks for forty-task instances](../../../figures/track_a/evaluation_budget/01_mean_ranks_n40.png)

![Original and diversified Tabu Search assignment diversity](../../../figures/track_a/evaluation_budget/04_tabu_assignment_diversity.png)
