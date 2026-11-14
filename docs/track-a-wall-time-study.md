# Track A Wall Time Study

**Release:** v0.8.1  
**Track:** A (area-constrained additive-cost partitioning)  
**Status:** implementation complete; revised pilot and confirmatory runs are user-executed

## 1. Why wall-time study exists

The first process CPU-time study pilot used `time.process_time()` as the primary limit. On the pilot machine, the recorded process-CPU clock advanced in coarse steps (approximately 15.625 ms), so the 10 ms and 50 ms limits were not resolved reliably. The Python clock API's advertised resolution alone was not enough to characterize the effective observed granularity on that machine.

wall-time study therefore adds a separate **elapsed wall-time** mode using `time.perf_counter_ns()`. Python documents `perf_counter` as a high-resolution performance counter that includes elapsed time during sleep; the `_ns` API avoids float precision loss. `process_time_ns()` remains recorded as a secondary CPU-consumption diagnostic. See the [Python time documentation](https://docs.python.org/3/library/time.html).

This is deliberately not called CPU-time budgeting. Wall time includes OS scheduling, preemption, background activity and waiting. For useful comparisons, run experiments serially on the same machine, with the machine otherwise idle and the same software environment.

The original process CPU-time study `cpu_time` mode remains available. Existing process CPU-time study CPU-time records and all expanded benchmark study/Track A algorithm expansion evaluation-budget results remain valid historical datasets. Do not merge CPU-time and wall-time archives.

## 2. wall-time study timing semantics

### Primary clock

- `budget_mode=wall_time` enforces `time.perf_counter_ns()` elapsed time.
- `budget_mode=cpu_time` retains `time.process_time_ns()` as its primary clock.
- Evaluation-budget mode remains unchanged in meaning.

Both time modes check the selected clock before each call to the canonical objective evaluator. This is a **cooperative deadline**, not OS-level preemption: an evaluator call or other algorithm operation already in progress may finish after the deadline. The observed overshoot is recorded.

If initialization consumes the entire budget before the algorithm's first evaluator call, the runner evaluates the guaranteed-feasible all-software assignment once as a fallback incumbent. That fallback is explicitly counted and its time contributes to the recorded overshoot.

### Recorded fields

Every time-limited record contains:

- primary time clock, elapsed time, budget, utilization and overshoot;
- wall time (`runtime_seconds` and `wall_time_seconds`);
- process CPU time (`cpu_time_seconds`), even in wall-time mode;
- objective evaluations, feasible evaluations and evaluations per primary-time second;
- stop reason, fallback flag and incumbent improvement timestamps;
- primary and secondary time-to-target fields where exact references exist.

Experiment metadata records `time.get_clock_info()` and an empirical granularity probe (minimum and median positive steps across repeated clock reads) for both `perf_counter_ns` and `process_time_ns`. This helps identify coarse effective clock behaviour that may not be obvious from the nominal resolution field.

## 3. Repetition policy

The CLI exposes two independent repetition counts:

- `--runs`: repetitions for each stochastic algorithm;
- `--deterministic-timing-repeats`: repetitions for each deterministic algorithm in either time-budget mode.

The two deterministic methods are `greedy_improvement` and `fm_partitioning`.

For the pilot, use **3 stochastic repetitions and 5 deterministic timing repetitions**. For confirmatory experiments, use **30 stochastic repetitions and 5 deterministic timing repetitions**. Repeated deterministic assignments are timing measurements, not independent solution-quality replications. Analysis collapses all observations to the instance/algorithm/budget level before ranking algorithms.

## 4. Pre-run exclusion of pilot/calibration instances

wall-time study adds `--exclude-instance-ids-file`. IDs in the file are removed from the selected suite **before problem loading, algorithm initialization or execution**. Metadata stores the exclusion-file SHA-256, the applied excluded IDs and the final selected instance list.

Use the existing task-size-specific files:

- `docs/track-a-wall-time-confirmatory-exclusions-n12.txt`
- `docs/track-a-wall-time-confirmatory-exclusions-n40.txt`
- `docs/track-a-wall-time-confirmatory-exclusions-n100.txt`

Each file removes 45 profile variants corresponding to the five `r00` graph skeletons (one per graph family) used for pilot selection at that task size. The confirmatory set therefore contains 180 instances across 20 independent graph skeletons per task size.

Because exclusion happens before execution, the analysis command does not need an exclusion file. The analyzer can also accept the same file for an already-preexcluded archive; metadata lets it recognize those IDs as intentionally excluded.

## 5. Revised wall-time pilot

Use the pilot instances listed in `docs/track-a-wall-time-pilot-instances.txt`: five balanced/moderate `r00` instances per task size, one for each graph family. These instances remain excluded (along with their nine paired profile variants) from confirmatory inference.

The revised exploratory budgets are:

- 0.05 seconds;
- 0.20 seconds;
- 0.80 seconds.

These are calibration points, not yet frozen confirmatory budgets. Review objective quality, evaluations, wall-time overshoot, CPU/wall ratio and stop reasons before choosing the final budget set.

With 5 instances × 3 budgets × (7 stochastic algorithms × 3 runs + 2 deterministic algorithms × 5 timing repeats), each task-size pilot produces **465 records**; all three sizes produce **1,395 records**.

### PowerShell — 12 tasks

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_wall_time_pilot_n12 `
  --budget-mode wall_time --time-budgets-seconds 0.05 0.2 0.8 `
  --max-evaluations-safety-cap 5000000 `
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing `
  --runs 3 --deterministic-timing-repeats 5 --base-seed 20261030 `
  --task-sizes 12 `
  --instance-ids chain__n012__comm-balanced__area-moderate__r00 fork_join__n012__comm-balanced__area-moderate__r00 layered__n012__comm-balanced__area-moderate__r00 sparse_random__n012__comm-balanced__area-moderate__r00 dense_random__n012__comm-balanced__area-moderate__r00 `
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

### PowerShell — 40 tasks

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_wall_time_pilot_n40 `
  --budget-mode wall_time --time-budgets-seconds 0.05 0.2 0.8 `
  --max-evaluations-safety-cap 5000000 `
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing `
  --runs 3 --deterministic-timing-repeats 5 --base-seed 20261030 `
  --task-sizes 40 --no-exact-references `
  --instance-ids chain__n040__comm-balanced__area-moderate__r00 fork_join__n040__comm-balanced__area-moderate__r00 layered__n040__comm-balanced__area-moderate__r00 sparse_random__n040__comm-balanced__area-moderate__r00 dense_random__n040__comm-balanced__area-moderate__r00
```

### PowerShell — 100 tasks

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_wall_time_pilot_n100 `
  --budget-mode wall_time --time-budgets-seconds 0.05 0.2 0.8 `
  --max-evaluations-safety-cap 5000000 `
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing `
  --runs 3 --deterministic-timing-repeats 5 --base-seed 20261030 `
  --task-sizes 100 --no-exact-references `
  --instance-ids chain__n100__comm-balanced__area-moderate__r00 fork_join__n100__comm-balanced__area-moderate__r00 layered__n100__comm-balanced__area-moderate__r00 sparse_random__n100__comm-balanced__area-moderate__r00 dense_random__n100__comm-balanced__area-moderate__r00
```

Run the three pilots one at a time. Do not run the full confirmatory experiment until the revised pilot has been inspected and the final budgets have been frozen.

### Analyze the pilot

```powershell
hwswbench-analyze-time /tmp/track_a_wall_time_pilot_n12/run_results.jsonl --output-dir /tmp/track_a_wall_time_analysis_n12
hwswbench-analyze-time /tmp/track_a_wall_time_pilot_n40/run_results.jsonl --output-dir /tmp/track_a_wall_time_analysis_n40
hwswbench-analyze-time /tmp/track_a_wall_time_pilot_n100/run_results.jsonl --output-dir /tmp/track_a_wall_time_analysis_n100
```

Review `summary_by_time_budget.csv`, `per_instance_summary.csv`, and the raw record fields `primary_time_utilization`, `primary_time_overshoot_seconds`, `cpu_time_seconds`, `wall_time_seconds`, `evaluations_used` and `stop_reason`. A reasonable final budget set should separate solution quality and search effort without excessive deadline overshoot or frequent evaluation-safety-cap stops.

## 6. Confirmatory experiment after pilot review

Once budgets have been selected and written into the protocol, use all nine algorithm variants and pre-exclude the corresponding `r00` pilot graph variants.

For each task size:

- 180 selected instances (225 suite instances minus 45 pre-run exclusions);
- 7 stochastic algorithms × 30 repetitions;
- 2 deterministic algorithms × 5 timing repetitions;
- each frozen wall-time budget selected after the pilot.

For three time budgets this is **118,800 records per task size** and **356,400 records total**. The time budget itself makes this a substantial experiment: with the provisional 0.05/0.20/0.80-second set, the all-runs-at-deadline upper bound is approximately 11.55 hours per task size, excluding process startup and output overhead. Actual runtime may be lower when deterministic methods terminate early or searches end naturally. Run one task size at a time and preserve the raw archives locally.

### 12 tasks

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_wall_time_confirmatory_n12 `
  --budget-mode wall_time --time-budgets-seconds 0.05 0.2 0.8 `
  --max-evaluations-safety-cap 5000000 `
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing `
  --runs 30 --deterministic-timing-repeats 5 --base-seed 20261030 `
  --task-sizes 12 `
  --exclude-instance-ids-file docs/track-a-wall-time-confirmatory-exclusions-n12.txt `
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

### 40 tasks

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_wall_time_confirmatory_n40 `
  --budget-mode wall_time --time-budgets-seconds 0.05 0.2 0.8 `
  --max-evaluations-safety-cap 5000000 `
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing `
  --runs 30 --deterministic-timing-repeats 5 --base-seed 20261030 `
  --task-sizes 40 --no-exact-references `
  --exclude-instance-ids-file docs/track-a-wall-time-confirmatory-exclusions-n40.txt
```

### 100 tasks

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_wall_time_confirmatory_n100 `
  --budget-mode wall_time --time-budgets-seconds 0.05 0.2 0.8 `
  --max-evaluations-safety-cap 5000000 `
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement tabu_search tabu_search_diversified fm_partitioning iterated_hill_climbing `
  --runs 30 --deterministic-timing-repeats 5 --base-seed 20261030 `
  --task-sizes 100 --no-exact-references `
  --exclude-instance-ids-file docs/track-a-wall-time-confirmatory-exclusions-n100.txt
```

Replace the provisional budget list with the frozen pilot-selected budget list before running. Do not select the final budgets after inspecting confirmatory results.

## 7. Merge and analyze

If algorithm subsets are run as separate archives, merge only archives with identical wall-time mode, budget list, selected IDs, exclusion hash, stochastic/deterministic repetition policy, seed, safety cap and suite manifest. `hwswbench-merge-results` checks these fields and rejects CPU-time/wall-time mixtures and duplicate run keys.

Analyze each size separately:

```powershell
hwswbench-analyze-time /tmp/track_a_wall_time_confirmatory_n12/run_results.jsonl --output-dir /tmp/track_a_wall_time_analysis_n12
hwswbench-analyze-time /tmp/track_a_wall_time_confirmatory_n40/run_results.jsonl --output-dir /tmp/track_a_wall_time_analysis_n40
hwswbench-analyze-time /tmp/track_a_wall_time_confirmatory_n100/run_results.jsonl --output-dir /tmp/track_a_wall_time_analysis_n100
```

The exclusion is already applied before execution; metadata preserves the applied IDs and hash, so no post-hoc exclusion is necessary. The analyzer creates instance summaries, time-budget summaries, cluster-aware Friedman and paired Wilcoxon tests with global Holm correction, and time-to-target summaries. Exact-reference time-to-target is reported only for 12-task instances.

For sharing results for independent analysis, the raw `run_results.jsonl` and `experiment_metadata.json` from each batch are sufficient. Convergence traces and generated summary directories are optional.

## 8. Interpretation limits

Wall time is a practical elapsed-time budget, not a measurement of energy, hardware-independent work or process CPU consumption. It is affected by machine load and OS scheduling. Report both wall time and process CPU time, the clock diagnostics, the machine/software environment and overshoot distributions. Keep process CPU-time study CPU-time results and wall-time study wall-time results as separate studies. The evaluation-budget expanded benchmark study/Track A algorithm expansion/Tabu Search diversification study studies remain a third, distinct protocol.
