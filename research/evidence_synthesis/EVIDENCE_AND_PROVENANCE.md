# Evidence and provenance register

This register identifies the exact benchmark inputs and result archives included in this repository. SHA-256 hashes identify file bytes. The compressed result archives preserve the original JSONL run records and experiment metadata; the analysis tables and plots are derived outputs.

## Preserved raw result archives

| Evidence | Repository path | Bytes | Records | SHA-256 |
|---|---|---:|---:|---|
| Track A evaluation-budget baseline portfolio | `results/track_a/evaluation_budget/raw_archives/evaluation_budget_baseline_runs.zip` | 37,011,460 | 163,350 | `0f6a4229526f314f17e773464961f925e520e5694a6160fd38133761edea0356` |
| Track A local-search additions | `results/track_a/evaluation_budget/raw_archives/evaluation_budget_local_search_additions.zip` | 6,653,199 | 82,350 | `a322e11fc514d80464563fc29beeb62b6fa063e30b5f8eeb41a06a52260fe0b6` |
| Track A diversified Tabu comparison | `results/track_a/evaluation_budget/raw_archives/evaluation_budget_tabu_diversification.zip` | 5,044,497 | 40,500 | `176138eb3a9803405a8f474432b93bee78637548d704be1ab08220aa87876716` |
| Track A process CPU-time calibration pilot | `results/track_a/wall_time/calibration/raw_archives/process_cpu_time_pilot.zip` | 972,648 | 1,215 | `0880e5111efedf3d55fcc6020e80ddc35d42953762836614206e0a7384de3ea0` |
| Track A elapsed wall-time calibration pilot | `results/track_a/wall_time/calibration/raw_archives/elapsed_wall_time_pilot.zip` | 1,072,785 | 1,395 | `f26557bfd4a7eaff8a4f0eb941d897e4fa64bf3bb57077886c27845fd7f2e736` |
| Track A wall-time confirmatory, 12 tasks | `results/track_a/wall_time/confirmatory/raw_archives/track_a_wall_time_confirmatory_n12.zip` | 49,719,813 | 118,800 | See [`metadata/archive_manifest.csv`](../../metadata/archive_manifest.csv) |
| Track A wall-time confirmatory, 40 tasks | `results/track_a/wall_time/confirmatory/raw_archives/track_a_wall_time_confirmatory_n40.zip` | 78,916,614 | 118,800 | See [`metadata/archive_manifest.csv`](../../metadata/archive_manifest.csv) |
| Track A wall-time confirmatory, 100 tasks | `results/track_a/wall_time/confirmatory/raw_archives/track_a_wall_time_confirmatory_n100.zip` | 96,135,916 | 118,800 | See [`metadata/archive_manifest.csv`](../../metadata/archive_manifest.csv) |
| Track B full scheduling experiment | `results/track_b/evaluation_budget/raw_archives/track_b_full_results.zip` | 1,791,782 | 43,680 | `5c72e8af01459f68479360c438845fc7bb07533cdde0d74ef31d37ddce38ef35` |

The three Track A wall-time shards preserve the `run_results.jsonl` and `experiment_metadata.json` members from the original combined archive. The original combined source archive was 224,772,829 bytes with SHA-256 `e9a1f3470cb7cfd7e8fd682a70247d9ab22f136bb77c09425d9648e7f0dab8da`. It is split here because an individual GitHub file cannot exceed 100 MB. The uncompressed wall-time JSONL records total approximately 2.56 GB.

## Compact analysis source archives

| Evidence | Repository path | Bytes | SHA-256 |
|---|---|---:|---|
| Track A baseline analysis export | `results/track_a/evaluation_budget/analysis_archives/baseline_evaluation_analysis.zip` | 2,054,740 | `8bdcc75cb58c4d358a2ffd9f468e7eb7f276f35a35dc6e985012fa5907563b6d` |
| Track A expanded evaluation analysis | `results/track_a/evaluation_budget/analysis_archives/local_search_combined_analysis.zip` | 518,204 | `24152931607e8a0d8a2f6a53ae19359945e82fe255a8d69ced92e583b4b366fc` |
| Track A Tabu diversification analysis | `results/track_a/evaluation_budget/analysis_archives/diversified_tabu_analysis.zip` | 286,094 | `a1dadd63313741f4be61b53202144a62bc3649466f84eb83d370e663c06425d0` |
| Track A wall-time confirmatory analysis | `results/track_a/wall_time/confirmatory/analysis_archives/track_a_wall_time_confirmatory_analysis.zip` | 2,022,137 | `5aab6ac4b382f6528c137b67f81abe78990895c3a8f8e88bfeb1909568e01ab4` |
| Track B full analysis export | `results/track_b/evaluation_budget/analysis_archives/track_b_full_analysis.zip` | 49,988 | `e21782cdae07b81ede45c699d8308d0f0dfdee3815534d21c5561064f59e7a0b` |

## Frozen benchmark and exact-reference hashes

| Asset | Repository path | SHA-256 |
|---|---|---|
| Track A core suite manifest | `instances/core_v1/manifest.json` | See [`metadata/benchmark_asset_manifest.csv`](../../metadata/benchmark_asset_manifest.csv) |
| Track A expanded suite manifest | `instances/expanded_v2_5rep/manifest.json` | `c18448382f4c171ef498003e74b7969d0831d5e1bb96c6bb580ce99701506d97` |
| Track B v1 suite manifest | `instances/track_b_v1/manifest.json` | `cf59a09ab7f9e94f13adfa3cb878b328f84a64d763ed8028eed3ae24cec2718b` |
| Track A core exact references | `references/exact_optima_core_v1.json` | See [`metadata/benchmark_asset_manifest.csv`](../../metadata/benchmark_asset_manifest.csv) |
| Track A expanded exact references | `references/exact_optima_expanded_v2_5rep.json` | `fd63fa6d285329033b2f0b526a99567ea2e62b0e2f00653413021f78cd2c013e` |
| Track B exact references | `references/track_b_exact_v1.json` | `57773703fc6d99b910ff1f2f39107374bfffa819a8c43d6d73c516cf153b221e` |

## Final study designs

| Component | Track A elapsed wall time | Track B evaluation budget |
|---|---|---|
| Suite instances | 675 expanded suite; 180 held-out instances per size | 240 |
| Task sizes | 12, 40, 100 | 6, 12, 20 |
| Independent skeletons | 20 per size in held-out subset | 20 per size |
| Algorithms | 9 variants | 4 algorithms |
| Budgets | 50, 200, 800 ms | 100, 500, 2,000 evaluations |
| Stochastic repetitions | 30 | 30 for GA and Tabu Search |
| Deterministic repetitions | 5 timing repetitions | 1 pass for List Scheduling and HEFT |
| Run records | 356,400 | 43,680 |
| Exact references | 12-task instances | All 80 six-task instances |

## Statistical and interpretation notes

- Profile variants share a graph skeleton. Confirmatory inference groups by the independent graph skeleton; 180 profile instances per task size are not 180 independent graph draws.
- The evaluation-budget archives for Track A preserve different algorithm portfolios and should be analyzed according to their stated comparison design.
- Track B constructive baselines are one-pass and budget-independent. Their results are recorded once and reused across the three metaheuristic budget strata.
- Two Track A wall-time records with extreme elapsed times are retained and flagged. The sensitivity analysis excluding them leaves mean ranks unchanged.
- Process CPU-time readings are secondary on the recorded Windows host. Track A wall-time uses the high-resolution monotonic performance counter.
- Track A additive objective values and Track B makespan values are different quantities and must not be numerically compared or pooled.
