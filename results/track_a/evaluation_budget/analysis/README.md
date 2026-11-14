# Track A evaluation-budget analysis

This directory contains the derived tables for the nine-variant Track A evaluation-budget comparison. The source run records are preserved in the sibling [`raw_archives/`](../raw_archives/) directory.

The three raw archives contain different experiment groups: the original five-method comparison, the three local-search additions, and the diversified Tabu Search follow-up. Their run counts and source hashes are recorded in [`metadata/archive_manifest.csv`](../../../../metadata/archive_manifest.csv) and in the research provenance register.

Important files include:

- `audit_summary.json`, `archive_validation.csv` and `batch_metadata.csv`: input and record checks.
- `heldout_instance_performance.csv` and `heldout_cluster_performance.csv`: instance- and skeleton-level summaries.
- `heldout_overall_ranks.csv` and `heldout_overall_omnibus_tests.csv`: overall ranks and cluster-aware tests.
- `heldout_pairwise_tests.csv`: paired comparisons and multiplicity corrections.
- `n12_exact_optimality_heldout.csv`: exact-reference results for twelve-task instances.
- `tabu_direct_comparison_heldout.csv` and related tables: original and diversified Tabu Search comparison.

The independent unit for confirmatory inference is the graph skeleton. Communication/area variants sharing the same skeleton are paired conditions and are grouped before statistical testing. Regeneration instructions are documented in [`scripts/README.md`](../../../../scripts/README.md).
