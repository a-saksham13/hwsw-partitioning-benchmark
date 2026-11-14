# Track A Process Cpu Time Study

**Release:** v0.8.0  
**Track:** A (area-constrained additive-cost partitioning)

## 1. Purpose

process CPU-time study retains the original objective-evaluation-limited experiment protocol and adds a separate CPU-time-limited mode. These modes answer different questions and must be analyzed separately:

- **Evaluation-limited:** Which method finds better solutions for the same number of calls to the canonical objective/feasibility evaluator?
- **CPU-time-limited:** Which method finds better solutions using the same amount of process CPU time?

The time-limited mode records evaluations used, objective quality, candidate feasibility, CPU time, wall time, stop reason, deadline overshoot, evaluation throughput, and time-to-target where a proven optimum exists.

## 2. What the CPU clock measures

The primary clock is Python's `time.process_time()`:

- It measures CPU time consumed by the current Python process.
- It excludes time spent sleeping or waiting for I/O.
- It includes algorithm initialization and search computation within the timed algorithm call.
- The canonical post-run feasibility/objective revalidation, JSON serialization and result-file writing are outside the primary search-time budget.
- Wall-clock runtime remains recorded separately as a secondary metric.

For a defensible comparison, run algorithms serially on the same machine and Python environment, close other CPU-intensive workloads, and record the environment metadata. CPU seconds are machine-dependent; do not compare absolute CPU-time numbers across different machines as though they were hardware-independent.

## 3. Deadline semantics and safety

The CPU-time deadline is **cooperative**, not hard OS preemption. The runner checks the process CPU clock before each call to the canonical evaluator. An evaluation that starts just before the deadline is allowed to finish. Time spent by an algorithm between evaluator calls is charged to the run and detected at the next evaluator boundary. Therefore:

- `cpu_time_seconds` is the measured algorithm-call CPU time.
- `cpu_time_budget_seconds` is the requested limit.
- `cpu_time_overshoot_seconds` is `max(0, cpu_time_seconds - cpu_time_budget_seconds)`.
- `stop_reason` distinguishes deadline interruption, natural algorithm termination and the secondary evaluation safety cap.
- A feasible all-software fallback is evaluated if initialization consumes the full budget before an algorithm makes its first evaluator call. This guarantees a feasible result and is counted as an evaluation.

Use `--max-evaluations-safety-cap` as a secondary guard, not as the primary stopping rule. A large default cap is provided to prevent unbounded loops.

## 4. Run repetition policy

Stochastic algorithms use the existing stable SHA-256 seed derivation, paired across algorithms and time budgets. Algorithm execution order is deterministically shuffled within each instance/budget/run block.

Deterministic methods (`greedy_improvement` and `fm_partitioning`) are repeated in CPU-time mode to estimate timing variation. Their output assignments are identical across timing repeats, so do not treat those repeated outputs as independent solution-quality replications. The supplied analysis first collapses the repeated runs to an instance/algorithm/time-budget median before ranking algorithms.

## 5. Time-to-target

For instances with proven exact references (the 12-task subset), the runner records the first process CPU time and wall time at which the best feasible incumbent reaches each target:

- within 1% of the proven optimum;
- within 0.5%;
- within 0.1%;
- the proven optimum, using the benchmark's documented numerical tolerance.

These are online first-hit times, not estimates from downsampled convergence plots. No proven-optimum time-to-target claim is made for 40- or 100-task instances because those instances do not have exhaustive references.

## 6. Pilot before full runs

The provisional pilot budgets are **0.01, 0.05 and 0.20 CPU seconds per run**. They are starting points, not universal recommendations. The pilot selects one balanced/moderate instance at replicate `r00` from each graph family and each task size (15 instances total). These graph skeletons are already part of the Tabu Search diversification study calibration exclusion set; their nine paired communication/area variants remain excluded from confirmatory inference.

Run one task-size command at a time. Example for 12 tasks:

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/track_a_process_cpu_pilot_n12 \
  --budget-mode cpu_time \
  --time-budgets-seconds 0.01 0.05 0.2 \
  --max-evaluations-safety-cap 5000000 \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing \
  --runs 3 --base-seed 20261030 --task-sizes 12 \
  --instance-ids chain__n012__comm-balanced__area-moderate__r00 fork_join__n012__comm-balanced__area-moderate__r00 layered__n012__comm-balanced__area-moderate__r00 sparse_random__n012__comm-balanced__area-moderate__r00 dense_random__n012__comm-balanced__area-moderate__r00 \
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

### 40 tasks

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/track_a_process_cpu_pilot_n40 \
  --budget-mode cpu_time --time-budgets-seconds 0.01 0.05 0.2 \
  --max-evaluations-safety-cap 5000000 \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing \
  --runs 3 --base-seed 20261030 --task-sizes 40 --no-exact-references \
  --instance-ids chain__n040__comm-balanced__area-moderate__r00 fork_join__n040__comm-balanced__area-moderate__r00 layered__n040__comm-balanced__area-moderate__r00 sparse_random__n040__comm-balanced__area-moderate__r00 dense_random__n040__comm-balanced__area-moderate__r00
```

### 100 tasks

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/track_a_process_cpu_pilot_n100 \
  --budget-mode cpu_time --time-budgets-seconds 0.01 0.05 0.2 \
  --max-evaluations-safety-cap 5000000 \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing \
  --runs 3 --base-seed 20261030 --task-sizes 100 --no-exact-references \
  --instance-ids chain__n100__comm-balanced__area-moderate__r00 fork_join__n100__comm-balanced__area-moderate__r00 layered__n100__comm-balanced__area-moderate__r00 sparse_random__n100__comm-balanced__area-moderate__r00 dense_random__n100__comm-balanced__area-moderate__r00
```

Each pilot task-size batch contains 405 records (5 instances × 3 CPU-time budgets × 9 algorithms × 3 repeats). Three sizes total 1,215 records. The nominal upper bound from the three requested budgets is about 35 CPU seconds per task size, although early termination may make actual consumption lower.

Inspect `summary_by_time_budget.csv` from the pilot and the raw `cpu_time_utilization`, `cpu_time_overshoot_seconds` and `stop_reason` fields. Freeze final time budgets before confirmatory runs. Choose budgets that give useful separation in objective quality and evaluation counts without routinely hitting the safety cap. Do not tune algorithm parameters on these pilot outputs and then reuse the same graph skeletons in confirmatory inference.

## 7. Full confirmatory experiment commands

The following commands use the provisional time budgets. Run them only after reviewing the pilot and freezing the budgets. All nine algorithms are rerun under the CPU-time protocol; evaluation-budget expanded benchmark study/Track A algorithm expansion/Tabu Search diversification study archives are not reused or merged into the CPU-time analysis.

### 12 tasks

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/track_a_process_cpu_n12 \
  --budget-mode cpu_time --time-budgets-seconds 0.01 0.05 0.2 \
  --max-evaluations-safety-cap 5000000 \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing \
  --runs 30 --base-seed 20261030 --task-sizes 12 \
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

### 40 tasks

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/track_a_process_cpu_n40 \
  --budget-mode cpu_time --time-budgets-seconds 0.01 0.05 0.2 \
  --max-evaluations-safety-cap 5000000 \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing \
  --runs 30 --base-seed 20261030 --task-sizes 40 --no-exact-references
```

### 100 tasks

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/track_a_process_cpu_n100 \
  --budget-mode cpu_time --time-budgets-seconds 0.01 0.05 0.2 \
  --max-evaluations-safety-cap 5000000 \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing \
  --runs 30 --base-seed 20261030 --task-sizes 100 --no-exact-references
```

At 30 repetitions for all nine algorithms (including repeated timing observations for the two deterministic methods), each size produces **182,250 run records**; all three sizes produce **546,750 records**. The runner flushes raw JSONL results as it proceeds. These are substantial runs; keep the complete output directories locally and upload only `run_results.jsonl` plus `experiment_metadata.json` for analysis.

## 8. Merge and analyze

If one task size was divided into multiple algorithm subsets, merge the raw CPU-time archives with `hwswbench-merge-results`. The merge utility validates time-budget mode, selected instances, suite hash, CPU-time budget list, seed, run count, safety cap and duplicate run keys. Do not merge CPU-time runs with evaluation-budget runs.

Analyze each task size separately and exclude the predeclared calibration skeletons using its size-specific exclusion file:

```bash
hwswbench-analyze-time /tmp/track_a_process_cpu_n12/run_results.jsonl \
  --output-dir /tmp/track_a_process_cpu_analysis_n12 \
  --exclude-instance-ids-file docs/track-a-wall-time-confirmatory-exclusions-n12.txt
```

Use `track-a-wall-time-confirmatory-exclusions-n40.txt` and `track-a-wall-time-confirmatory-exclusions-n100.txt` for the other sizes. These remove the 45 profile variants corresponding to the five `r00` graph skeletons in each task-size cell, leaving 180 instances across 20 independent graph skeletons per size.

The time-analysis tool creates per-instance medians and run-variability summaries, cluster-aware Friedman and paired Wilcoxon rank tests (with global Holm correction), and exact-reference time-to-target summaries. It reports within-instance CPU/wall timing standard deviations separately from variation across instances. Failed runs remain in the archive; they are included in run-success rates and count as misses in exact-reference time-to-target hit rates. Upload the raw JSONL and metadata if a second, independent analysis is required; the large convergence and summary outputs are not required.

## 9. Interpretation limitations

A CPU-time budget is meaningful only with the environment reported. It does not represent energy, total system latency or abstract hardware-independent work. Cooperative deadlines can overshoot; report the observed overshoot distribution. Evaluation throughput is a diagnostic, not an objective-quality metric. Compare final objective quality at equal CPU budgets and use cluster-aware statistics; report exact time-to-target only where proven references exist. Preserve the historical evaluation-budget study as a distinct complementary experiment.
