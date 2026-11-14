# Track A Tabu Search Diversification

## 1. Motivation

The Track A algorithm expansion run-level diagnostics showed that the original `tabu_search` implementation produced the same final assignment across all 30 repetitions for every 100-task benchmark instance at both budgets. It also produced the same assignment in 224 of 225 instances at the 400-evaluation budget for 40-task instances.

The original implementation always started from the all-software assignment, scanned task flips in index order, and selected the unique lowest-cost admissible move when one existed. Random tenure jitter alone did not create meaningful run-to-run variation on these cases.

Tabu Search diversification study adds a separately named algorithm, `tabu_search_diversified`, rather than changing the historical `tabu_search` implementation. This preserves Track A algorithm expansion reproducibility and allows the new run archive to be merged alongside the old results without algorithm-key collisions.

## 2. Algorithm changes

`tabu_search_diversified` retains the guaranteed-feasible all-software start, canonical Track A evaluator, one-task-flip neighbourhood, tabu memory, aspiration criterion, and evaluation-budget semantics. It adds two controlled diversification mechanisms.

### 2.1 Conditional 1-for-1 exchange neighbourhood

Every iteration first evaluates the complete one-task-flip neighbourhood. If the best admissible one-bit move improves the current solution, the algorithm follows the best one-bit move, preserving the original search trajectory. If there is no improving admissible one-bit move, it samples up to `swap_candidates` distinct pairs consisting of:

- one task currently assigned to hardware; and
- one task currently assigned to software.

For each sampled pair, the algorithm moves the hardware task to software and the software task to hardware. The canonical evaluator decides feasibility and objective value. This exchange may be feasible and beneficial even when adding the software task alone would violate the area limit.

The exchange sample is seeded and is only evaluated at a one-flip local optimum or when no improving one-bit move is admissible. This avoids spending a fixed exchange budget on every productive iteration.

### 2.2 Seeded near-tie selection

Among admissible moves, the algorithm selects randomly from the moves whose objective is within a small relative tolerance of the best admissible move:

`move_tolerance_fraction * max(abs(best_objective), 1)`

The default fraction is 0.0005 (0.05%). This is intentionally much smaller than a broad greedy-randomized candidate list. It permits seeded exploration among near-equivalent moves while limiting the quality penalty from selecting a slightly worse move.

### 2.3 Tabu attributes and aspiration

- A one-bit flip is keyed by its task index.
- A 1-for-1 exchange is keyed by its unordered task pair, so the reverse exchange is tabu.
- The selected move attribute is tabu for a seeded tenure based on `tabu_tenure` and `tenure_jitter`.
- A tabu move is allowed if it improves the global incumbent (aspiration).
- If all feasible moves are tabu, the earliest-expiring feasible move is selected, with objective and seeded near-tie selection.

### 2.4 Evaluation-budget accounting

Every canonical evaluator call consumes one objective evaluation, including infeasible candidates and sampled exchanges. The complete selected neighbourhood must be evaluated before a move is accepted. If the budget ends part-way through a neighbourhood, the partial scan is not used to select a move; the best feasible assignment already evaluated is returned.

## 3. Default parameters

| Parameter | Default | Meaning |
|---|---:|---|
| `tabu_tenure` | 7 | Base tabu tenure in iterations |
| `tenure_jitter` | 2 | Seeded integer jitter around base tenure |
| `swap_candidates` | 12 | Maximum number of sampled exchanges when one-bit search has no improving admissible move |
| `move_tolerance_fraction` | 0.0005 | Relative near-tie window for seeded move selection |

`swap_candidates=0` disables exchange moves. `move_tolerance_fraction=0` restricts random selection to exact objective ties.

The original `tabu_search` keeps its original defaults and implementation. The new algorithm name is `tabu_search_diversified`.

## 4. Exploratory calibration and confirmatory-analysis safeguard

A small engineering pilot was used to select the defaults. It evaluated five representative instances per task size (one per graph family), 12 paired seeds per instance, and the larger Track A algorithm expansion budget for each task size: 300 evaluations at 12 tasks, 1,000 at 40 tasks, and 2,500 at 100 tasks. These checks were diagnostic only; they are not a confirmatory benchmark and must not be used as standalone evidence of superiority.

The pilot instances were the `compute_dominant` / `tight` / `r00` instance for each family and task size. Because each such instance shares an underlying graph skeleton with eight other communication/area variants, all nine variants for each of these 15 graph skeletons are excluded from confirmatory Tabu Search diversification study inference. The file `docs/track-a-tabu-calibration-exclusions.txt` lists the 135 excluded instance IDs.

The pilot showed that the revised method produced substantially more distinct final assignments across seeds on the sampled 40- and 100-task cases. Its median paired objective difference versus the original Track A algorithm expansion Tabu Search was approximately -21.0 objective units for 40-task samples and +4.0 for 100-task samples (about +0.05% relative to the sampled baseline median). These small-sample diagnostic observations motivate a full evaluation but do not establish a general performance improvement. The 12-task sample was effectively tied in median objective.

**Do not tune the Tabu Search diversification study parameters further on the remaining benchmark suite and then report that same suite as an untouched test set.** Treat the defaults above as frozen for the follow-up. If further tuning becomes necessary, create a separate development suite or reserve additional independent graph skeletons before the confirmatory run.

## 5. Smoke tests

Run one small smoke test per task size before the full additions. The commands below use PowerShell line continuations.

**12 tasks:**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_tabu_smoke_n12 `
  --algorithms tabu_search_diversified `
  --budgets 120 300 --runs 3 --base-seed 20261030 `
  --graph-families chain --task-sizes 12 `
  --communication-profiles balanced --area-profiles moderate `
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

**40 tasks:**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_tabu_smoke_n40 `
  --algorithms tabu_search_diversified `
  --budgets 400 1000 --runs 3 --base-seed 20261030 `
  --graph-families chain --task-sizes 40 `
  --communication-profiles balanced --area-profiles moderate `
  --no-exact-references
```

**100 tasks:**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_tabu_smoke_n100 `
  --algorithms tabu_search_diversified `
  --budgets 1000 2500 --runs 3 --base-seed 20261030 `
  --graph-families chain --task-sizes 100 `
  --communication-profiles balanced --area-profiles moderate `
  --no-exact-references
```

Each smoke selects five chain instances and should produce 30 successful records. Do not combine smoke records with the full benchmark archives.

## 6. Full Tabu Search diversification study additions-only runs

Run only `tabu_search_diversified`; do not rerun the original eight methods. The commands retain the expanded benchmark study/Track A algorithm expansion frozen suite, selected instances, base seed, budgets, and 30 stochastic repetitions.

**12 tasks (13,500 records):**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_diversified_tabu_n12 `
  --algorithms tabu_search_diversified `
  --budgets 120 300 --runs 30 --base-seed 20261030 `
  --task-sizes 12 `
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

**40 tasks (13,500 records):**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_diversified_tabu_n40 `
  --algorithms tabu_search_diversified `
  --budgets 400 1000 --runs 30 --base-seed 20261030 `
  --task-sizes 40 --no-exact-references
```

**100 tasks (13,500 records):**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_diversified_tabu_n100 `
  --algorithms tabu_search_diversified `
  --budgets 1000 2500 --runs 30 --base-seed 20261030 `
  --task-sizes 100 --no-exact-references
```

Total: 40,500 new run records. The full Tabu Search diversification study batches were not executed during packaging.

## 7. Merge and analyze

For each task size, merge the raw expanded benchmark study archive, the raw Track A algorithm expansion additions archive, and the new Tabu Search diversification study archive in one call. The Tabu Search diversification study algorithm identifier is distinct from `tabu_search`, so it does not collide with the historical Track A algorithm expansion data.

Example for 12 tasks:

```powershell
hwswbench-merge-results `
  /tmp/track_a_baseline_n12/run_results.jsonl `
  /tmp/track_a_additions_n12/run_results.jsonl `
  /tmp/track_a_diversified_tabu_n12/run_results.jsonl `
  --output /tmp/track_a_combined_with_diversified_tabu_n12/run_results.jsonl
```

Use corresponding paths for 40 and 100 tasks. Then perform confirmatory analysis while excluding all calibration variants:

```powershell
hwswbench-analyze `
  /tmp/track_a_combined_with_diversified_tabu_n12/run_results.jsonl `
  --output-dir /tmp/track_a_tabu_analysis_n12 `
  --suite-root instances/expanded_v2_5rep `
  --exclude-instance-ids-file docs/track-a-tabu-calibration-exclusions.txt
```

Repeat for the other task sizes. The analysis report records the number of excluded IDs and records. After exclusion, there should be 180 analyzed instances and 20 independent graph skeletons per task size. The nine profile variants belonging to a skeleton are still collapsed into one independent graph-cluster observation.

## 8. Interpretation

Tabu Search diversification study should be described as a diversification and neighbourhood-expansion variant of Tabu Search. It is not a reproduction of a particular published algorithm. Compare it with the historical Track A algorithm expansion `tabu_search` and the other methods using the same paired instances and budgets, while reporting both solution quality and runtime. A higher number of distinct assignments is evidence of increased search diversity, not by itself evidence of better optimization quality.
