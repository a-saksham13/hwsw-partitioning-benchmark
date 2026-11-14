# Research evidence synthesis

This folder contains the consolidated interpretation of the completed Track A and Track B studies, the source-artifact hash register, and compact machine-readable summary tables.

- [`FINAL_RESEARCH_SYNTHESIS.md`](FINAL_RESEARCH_SYNTHESIS.md): problem definitions, benchmark designs, results, statistical interpretation and limitations.
- [`EVIDENCE_AND_PROVENANCE.md`](EVIDENCE_AND_PROVENANCE.md): source archives, suite manifests, exact-reference hashes and included file locations.
- `research_summary.json`: machine-readable summary of the two studies.
- `track_a_walltime_leaders.csv` and `track_b_evaluation_budget_leaders.csv`: descriptive leaders by size and budget.
- `omnibus_statistical_evidence.csv` and `pairwise_correction_summary.csv`: summary of omnibus and pairwise statistical evidence.
- `track_a_exact_optimality_n12.csv` and `track_b_exact_optimality_n6.csv`: exact-reference findings for the supported task sizes.
- `evidence/`: selected source analysis tables from Track A and Track B.
- `figures/`: cross-track comparison figures.

![Track A mean-rank summary](figures/track_a_mean_rank_heatmap.png)

![Track B mean-rank summary](figures/track_b_mean_rank_heatmap.png)

The full run-level records are preserved in compressed archives under [`../../results/`](../../results/README.md). Derived tables do not replace the raw records.
