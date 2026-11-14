# Running experiments

The repository contains frozen inputs and archived results for both tracks. The commands below describe how to run new experiments using the same interfaces. Full research runs are compute-intensive; small subsets are useful for checking an installation and output format.

## Installation and tests

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev,analysis,ilp]"
python -m pytest -q
```

## Track A: evaluation-count experiments

The evaluation-count mode is the original Track A protocol. Run a task size separately because the budgets differ by size. For the expanded suite, the original five-algorithm budget settings are 120/300 evaluations at 12 tasks, 400/1,000 at 40 tasks, and 1,000/2,500 at 100 tasks. The later algorithms use the same instance IDs and compatible budget settings documented in the Track A algorithm and benchmark design files.

Example for a small subset:

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/track_a_smoke \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement \
  --budgets 120 300 --runs 3 --base-seed 20261030 \
  --graph-families chain --task-sizes 12 \
  --communication-profiles compute_dominant --area-profiles tight \
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

The complete archive groups for the final evaluation-budget comparison are in `results/track_a/evaluation_budget/raw_archives/`. The derived held-out tables are in the corresponding `analysis/` directory.

## Track A: elapsed wall-time experiments

The final Track A time-limited study uses `--budget-mode wall_time`, `--time-budgets-seconds 0.05 0.20 0.80`, 30 stochastic repetitions, and five deterministic timing repetitions. The confirmed held-out design excludes the calibration instances before execution. The task-size-specific exclusion lists are in `docs/track-a-wall-time-confirmatory-exclusions-n12.txt`, `...-n40.txt`, and `...-n100.txt`.

The full archived confirmatory results are preserved as three task-size ZIP files under `results/track_a/wall_time/confirmatory/raw_archives/`. Their extracted JSONL records are intentionally not duplicated outside those archives.

The wall-time runner uses a cooperative deadline checked during algorithm/evaluator work, not an operating-system hard interrupt. The reported overshoot is therefore part of the timing record. `perf_counter_ns()` is the primary clock; process CPU time is a secondary diagnostic.

## Track B: scheduling-aware experiments

Run the four Track B methods with the same makespan evaluator and schedule decoder:

```bash
hwswbench-run-track-b \
  --suite-root instances/track_b_v1 \
  --output-dir /tmp/track_b_results \
  --algorithms list_scheduling heft genetic_algorithm tabu_search \
  --budgets 100 500 2000 --runs 30 --base-seed 20261113 \
  --reference-file references/track_b_exact_v1.json

hwswbench-analyze-track-b \
  --results-dir /tmp/track_b_results \
  --output-dir /tmp/track_b_analysis
```

List Scheduling and HEFT are one-pass baselines. Their output is recorded once per instance and reused across the three search-budget comparisons; GA and Tabu Search use the requested repetitions for each budget. The archived full experiment and its analysis are in `results/track_b/evaluation_budget/`.

## Output and statistical interpretation

Run-level results are stored in JSONL with experiment metadata. Summary tables are derived from those records. The independent statistical unit is the graph skeleton: profile variants sharing a skeleton are paired conditions, not independent graph samples. Exact optimality gaps are reported only for instances with a proven exact reference.
