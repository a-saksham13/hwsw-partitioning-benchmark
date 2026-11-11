# Running experiments

This directory contains an example parameter override file and describes the supported ways to run the benchmark. The primary research archives are already included under `../results/`; a new run is not required to inspect or reproduce the published analysis.

## Install

```bash
python -m pip install -e ".[dev]"
```

For analysis and optional MILP support:

```bash
python -m pip install -e ".[dev,analysis,ilp]"
```

## Objective-evaluation budget

The main comparison limits the number of calls to the shared objective evaluator. The budgets used in the expanded-suite study are:

| Tasks | Budgets | Stochastic repetitions |
|---:|---:|---:|
| 12 | 120, 300 evaluations | 30 |
| 40 | 400, 1,000 evaluations | 30 |
| 100 | 1,000, 2,500 evaluations | 30 |

The deterministic methods in the primary comparison are run once per instance and budget. The post-run canonical feasibility/objective verification is recorded separately and is not charged to the optimizer's evaluation budget. Wall-clock runtime is measured but is not enforced as a cutoff in this protocol.

For a small test on one graph family and a 12-task instance:

```bash
hwswbench-run-experiments \
  --suite-root instances/expanded_v2_5rep \
  --output-dir /tmp/hwsw-smoke \
  --algorithms random_search simulated_annealing genetic_algorithm binary_pso greedy_improvement \
  --budgets 120 300 --runs 3 --base-seed 20261030 \
  --graph-families chain --task-sizes 12 \
  --communication-profiles balanced --area-profiles moderate \
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

## Time-budget modes

The code also supports two separate timing modes:

- `cpu_time`: enforced using process CPU time. On the recorded Windows host, short intervals were quantized in 15.625 ms increments; see [`../docs/process-cpu-time-budgeting.md`](../docs/process-cpu-time-budgeting.md).
- `wall_time`: enforced using elapsed time from `time.perf_counter_ns()`. The wall-time calibration pilot and proposed held-out exclusions are documented in [`../docs/wall-time-budgeting-and-calibration.md`](../docs/wall-time-budgeting-and-calibration.md).

Both are cooperative deadlines checked at evaluator boundaries. They are not hard operating-system interrupts, so deadline overshoot is measured and retained. CPU time measures processor time used by the process; wall time includes time while the process is waiting or descheduled. Keep archives from the two modes separate.

The included timing data are pilot calibration studies only. The full confirmatory time-budget experiment has not been run. The proposed wall-time budgets are 0.05, 0.20, and 0.80 seconds; using them for a new study should be described as a new experiment rather than as a reproduction of completed results.

## Results and analysis

Each run directory contains an `experiment_metadata.json` file and `run_results.jsonl`, with run-level configuration, seeds, environment, assignments, feasibility, objective decomposition, evaluation counts, timing, and stop reason. Time-budget output may also include convergence checkpoints and per-run time/evaluation diagnostics.

The main evaluation-budget analysis is regenerated with the standalone scripts in [`../scripts/README.md`](../scripts/README.md). Timing JSONL files are analysed with:

```bash
hwswbench-analyze-time path/to/run_results.jsonl --output-dir path/to/analysis
```

Full-scale studies are intentionally not run as part of the automated test suite.
