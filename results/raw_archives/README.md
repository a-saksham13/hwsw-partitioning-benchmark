# Raw experiment archives

These ZIP files preserve the source archives for the experimental results. Their contents are run-level records and metadata, not summary-only exports.

| Archive | Study group | Records |
|---|---|---:|
| `evaluation_budget_baseline_runs.zip` | Random Search, Simulated Annealing, GA, Binary PSO, Greedy Improvement | 163,350 |
| `evaluation_budget_local_search_additions.zip` | Original Tabu Search, FM-style partition refinement, Iterated Hill Climbing | 82,350 |
| `evaluation_budget_tabu_diversification.zip` | Diversified Tabu Search | 40,500 |
| `process_cpu_time_pilot.zip` | Process-CPU-time calibration pilot | 1,215 |
| `elapsed_wall_time_pilot.zip` | High-resolution elapsed wall-time calibration pilot | 1,395 |

The three evaluation-budget archives total 286,200 records over the 675-instance expanded suite. The initial 12-task pilot (21,780 records) is stored in extracted form under [`../initial_12task_pilot/`](../initial_12task_pilot/). The two timing pilots total 2,610 records. Across these four research study groups there are 310,590 run records.

The archive names are descriptive. The analysis scripts retain the option names `--m5`, `--m6`, and `--m6-1` solely for command-line compatibility. SHA-256 hashes, byte sizes, and record counts are in [`../../metadata/archive_manifest.csv`](../../metadata/archive_manifest.csv).
