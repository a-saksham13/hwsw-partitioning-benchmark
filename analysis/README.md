# Consolidated evaluation-budget analysis

The CSV and JSON files in this directory are derived from the three raw evaluation-budget archives in [`../results/raw_archives/`](../results/raw_archives/). They contain the final nine-algorithm held-out comparison and supporting integrity checks.

| File | Purpose |
|---|---|
| `audit_summary.json` | Overall archive, feasibility, budget, duplicate-key, hash, and seed-pairing audit. |
| `archive_validation.csv` | Validation summary for each source archive/batch. |
| `batch_metadata.csv` | Run batch settings and completion status. |
| `suite_coverage.csv` | Coverage of families, sizes, profiles, and replicates. |
| `input_archive_hashes.csv` | Original evaluation-archive sizes and SHA-256 checksums. |
| `instance_algorithm_summary.csv` | Per-instance algorithm summaries used in downstream calculations. |
| `heldout_instance_performance.csv` | Instance-level median objectives, ranks, and relative performance. |
| `heldout_cluster_performance.csv` | Graph-skeleton-level values used for inference. |
| `heldout_overall_ranks.csv` | Mean algorithm ranks for each of the six size/budget comparisons. |
| `heldout_overall_omnibus_tests.csv` | Cluster-aware Friedman permutation tests and Holm correction. |
| `heldout_pairwise_tests.csv` | Paired comparisons for all algorithm pairs and multiplicity corrections. |
| `heldout_profile_ranks.csv` | Descriptive ranks by communication, area, and graph family. |
| `n12_exact_optimality_heldout.csv` | Exact gaps and optimum-hit summaries for 12-task held-out instances. |
| `heldout_convergence_summary.csv` | Held-out convergence checkpoints. |
| `resource_use_heldout.csv` | Evaluation and recorded runtime summaries. |
| `tabu_direct_comparison_heldout.csv` | Held-out original-versus-diversified Tabu comparison. |
| `tabu_direct_comparison_by_skeleton.csv` | Tabu paired improvements at graph-skeleton level. |
| `tabu_paired_run_comparisons.csv` | Run-level paired Tabu comparisons before aggregation. |
| `tabu_assignment_diversity_heldout.csv` | Number of unique final assignments across repeated runs. |

The statistical unit for confirmatory tests is the independent graph skeleton. The nine paired communication/area variants and repeated runs are aggregated before inference; they are not counted as additional independent graph samples.

Regeneration commands are in [`../scripts/README.md`](../scripts/README.md). The 50,000-permutation outputs included here are the study results. Running a smaller number of permutations is suitable for a smoke test only.
