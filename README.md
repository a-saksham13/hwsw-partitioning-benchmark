# Reproducible Benchmarking for Hardware/Software Partitioning

A research framework and experimental study for comparing algorithms that assign tasks in an embedded application to software or dedicated hardware under a shared hardware-area limit.

The repository includes the Python implementation, tests, two frozen benchmark suites, exact small-instance references, raw experiment archives, analysis tables, plotting scripts, figures, technical notes, and a consolidated research report.

## At a glance

| Item | Included work |
|---|---:|
| Frozen synthetic task-graph instances | **675** in the expanded suite, plus 270 in the earlier core suite |
| Graph families | 5 |
| Task sizes | 12, 40, and 100 tasks |
| Independent graph skeletons in expanded suite | 75 |
| Algorithm variants in the main comparison | 9 |
| Main evaluation-budget run records | **286,200** |
| Initial 12-task pilot records | 21,780 |
| Process-CPU-time pilot records | 1,215 |
| Elapsed wall-time pilot records | 1,395 |
| Research run records across these four study groups | **310,590** |
| Exact references in expanded suite | 225 (all 12-task instances) |

A separate 52-record development smoke test is included as a software check and is not counted in the research total above.

## What problem is studied?

Each task is assigned either to software or to hardware. Hardware can have a lower task cost, but it consumes a limited area budget. A communication cost is added when a dependency connects tasks assigned to different platforms.

![Illustration of the assignment model](figures/problem_model.png)

The benchmark minimizes the sum of task costs and hardware/software boundary costs, subject to a hardware-area limit. In the model, `x = 0` means software and `x = 1` means hardware.

**Scope boundary:** this is a synthetic, area-constrained additive-cost assignment problem. It is not an end-to-end execution-time or makespan model. It does not schedule tasks, model CPU/FPGA overlap or bus contention, or use measurements from a physical processor or FPGA. The DAG represents dependencies for boundary-cost calculation; it is not used to simulate a schedule. The benchmark is not claimed to represent every embedded application.

The mathematical definition and assumptions are in [`docs/problem-formulation.md`](docs/problem-formulation.md). The suite generation rules are in [`docs/benchmark-suite-v1.md`](docs/benchmark-suite-v1.md) and [`docs/expanded-benchmark-design.md`](docs/expanded-benchmark-design.md).

## Benchmark design

The expanded suite contains 675 frozen JSON instances:

- **Graph families:** chain, fork-join, layered, sparse-random, and dense-random.
- **Task counts:** 12, 40, and 100.
- **Communication profiles:** compute-dominant, balanced, and communication-dominant.
- **Hardware-area profiles:** tight, moderate, and loose.
- **Independent replicates:** five graph skeletons per family and task size.

Each graph skeleton is reused across its nine communication/area combinations. Those nine conditions are paired variants of the same skeleton, not nine independent graphs. The expanded design therefore has 75 independent skeletons. The earlier core suite contains two replicates per family and size (270 instances).

Exhaustive optimum references are supplied for all 225 expanded-suite 12-task instances. The 40-task and 100-task suite instances do not have proven exact references in this release.

## Algorithms compared

The main evaluation-budget study compares nine variants using the same objective evaluator:

1. Random Search
2. Simulated Annealing
3. Genetic Algorithm
4. Binary Particle Swarm Optimization
5. Greedy Improvement
6. Original Tabu Search
7. Diversified Tabu Search
8. Area-constrained FM-style partition refinement
9. Iterated Hill Climbing

The FM-style method is an area-constrained adaptation using single-task moves and best-prefix retention. It should not be described as a direct implementation of a balanced graph-bisection algorithm. The diversified Tabu method adds a bounded exchange neighbourhood and seeded near-tie selection while preserving the original Tabu implementation as a separate comparison method. Method details and defaults are in [`docs/algorithm-baselines-v1.md`](docs/algorithm-baselines-v1.md), [`docs/additional-search-algorithms.md`](docs/additional-search-algorithms.md), and [`docs/tabu-search-diversification.md`](docs/tabu-search-diversification.md).

## Main evaluation-budget findings

The 286,200-record comparison used objective-evaluation limits scaled by task size. Stochastic algorithms were run 30 times per instance and budget; deterministic methods were run once. The confirmatory analysis excludes the five calibration skeletons in each task-size group, leaving 180 instances and 20 independent graph skeletons per size.

There is no single best algorithm across all settings. FM-style partitioning has the best mean rank at 12 tasks/120 evaluations and 40 tasks/1,000 evaluations. GA is best-ranked at 12 tasks/300, 40 tasks/400, and both 100-task budgets. After correction for multiple comparisons, the GA/FM difference at 40 tasks/1,000 evaluations and GA's lead at both 100-task budgets are statistically distinguishable. The other top-versus-runner-up comparisons are not.

![Mean algorithm ranks for 100-task instances](figures/evaluation_budget/01_mean_ranks_n100.png)

![Performance profiles for 100-task instances](figures/evaluation_budget/02_performance_profiles_n100.png)

![Exact optimality gaps for held-out 12-task instances](figures/evaluation_budget/03_n12_exact_optimality_gaps.png)

![Convergence summaries for 100-task instances](figures/evaluation_budget/08_convergence_n100.png)

The exact 12-task comparison shows small median-run gaps for several methods. No proven-optimality claim is made for 40-task or 100-task instances. The complete tables and statistical details are in [`analysis/`](analysis/README.md) and the [consolidated research report](reports/evaluation-budget-study-report.md).

### Tabu Search diversity finding

Diversified Tabu Search returns more distinct final assignments on larger graphs, but that additional diversity does not produce a consistent improvement in objective quality. In the held-out comparison, original Tabu Search is significantly better at 100 tasks and 1,000 evaluations after correction. The original method remains the stronger default for this benchmark; the diversified method is retained as an exploration variant.

![Distinct assignments produced by original and diversified Tabu Search](figures/evaluation_budget/04_tabu_assignment_diversity.png)

![Paired objective-quality difference for the two Tabu variants](figures/evaluation_budget/05_tabu_quality_difference.png)

## Earlier 12-task pilot

An earlier pilot evaluated the first five methods on 90 twelve-task instances. These were formed from five graph families, two independent graph replicates per family, and nine paired communication/area variants per graph skeleton. The study used 120- and 300-evaluation budgets and 30 repetitions for each stochastic method, producing 21,780 run records.

GA had the best overall mean rank at both budgets in this pilot. BPSO was the next strongest stochastic method at the higher budget, while Random Search was generally weakest. Greedy Improvement was competitive at the lower budget but did not benefit from the larger cap after reaching a one-task local optimum. The 90 files represent only ten independent graph skeletons, so these findings are an early, small-sample comparison rather than the main confirmatory result.

![Performance profiles from the earlier 12-task pilot](figures/initial_pilot/performance_profiles.png)

![Exact optimality gaps from the earlier 12-task pilot](figures/initial_pilot/exact_optimality_gaps.png)

The complete pilot records and supporting statistics are in [`results/initial_12task_pilot/`](results/initial_12task_pilot/README.md) and [`results/initial_12task_pilot_analysis/`](results/initial_12task_pilot_analysis/README.md).

## Time-budget calibration pilots

The repository also includes two separate timing pilots. They are useful for checking timing behaviour and selecting candidate budgets, but neither is a confirmatory algorithm-ranking study.

**Process CPU-time pilot:** 1,215 records across 15 selected instances. On the recorded Windows host, the effective `process_time()` updates occurred in 15.625 ms steps, and 124 records had zero measured CPU time. This makes very short process-CPU deadlines unreliable on that environment. The raw data and analysis are under [`results/time_budget_pilots/cpu_time/`](results/time_budget_pilots/cpu_time/).

![Process CPU-time pilot ranks for 100-task instances](figures/cpu_time_pilot/rank_vs_budget_n100.png)

**Elapsed wall-time calibration pilot:** 1,395 records across 15 selected instances. The primary `perf_counter_ns()` clock showed 100 ns observed increments. Maximum recorded deadline overshoot was 14.81 ms for 12-task cases, 6.97 ms for 40-task cases, and 3.01 ms for 100-task cases. The pilot selected 0.05 s, 0.20 s, and 0.80 s as candidate budgets for a future held-out study.

![Elapsed wall-time pilot ranks for 100-task instances](figures/wall_time_pilot/mean_rank_n100.png)

![Objective evaluations per second in the wall-time pilot](figures/wall_time_pilot/evaluations_per_second_n100.png)

**Important:** the full confirmatory CPU-time and wall-time experiments have not been run. The time-budget results in this repository are calibration pilots only. Their five selected graph skeletons per size are too few for population-wide statistical conclusions. The timing modes are separate from the evaluation-count protocol and must not be pooled as though they used the same budget.

See [`docs/process-cpu-time-budgeting.md`](docs/process-cpu-time-budgeting.md) and [`docs/wall-time-budgeting-and-calibration.md`](docs/wall-time-budgeting-and-calibration.md) for clock definitions, exclusions, and the candidate wall-time protocol.

## Reproducing the work

The package supports Python 3.10 or later. The core benchmark and heuristic implementations have no mandatory third-party runtime dependencies. Optional dependencies are grouped in `pyproject.toml`.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,analysis,ilp]"
python -m pytest -q
```

The frozen instance files and their SHA-256 manifests are the source of truth. The repository includes the original experiment archives, so the consolidated evaluation-budget tables and figures can be regenerated without rerunning the algorithms:

```bash
python scripts/analyze_results.py \
  --m5 results/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/raw_archives/evaluation_budget_tabu_diversification.zip \
  --output-dir analysis \
  --permutations 50000

python scripts/analyze_convergence.py \
  --m5 results/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/raw_archives/evaluation_budget_tabu_diversification.zip \
  --analysis-dir analysis \
  --output analysis/heldout_convergence_summary.csv

python scripts/generate_plots.py \
  --analysis-dir analysis \
  --output-dir figures/evaluation_budget \
  --dpi 180
```

The command-line option names retain their historical `--m5`, `--m6`, and `--m6-1` labels for compatibility with the source scripts; the repository's archive filenames and documentation use descriptive names.

The timing-pilot JSONL files are already extracted alongside their original raw ZIP archives. For example:

```bash
hwswbench-analyze-time \
  results/time_budget_pilots/wall_time/raw/task_100/run_results.jsonl \
  --output-dir /tmp/wall-time-analysis
```

The experiment runner can also be used for smaller controlled runs. Its options are documented in [`experiments/README.md`](experiments/README.md). Full-scale runs are deliberately not part of the test suite.

## Repository layout

```text
src/hwswbench/       Benchmark model, algorithms, experiment runner and analysis modules
 tests/              Automated correctness and protocol tests
 instances/          Frozen core and expanded synthetic benchmark suites
 references/         Exhaustive optimum references for 12-task instances
 results/             Raw archives, pilot runs and derived pilot analysis
 analysis/             Consolidated evaluation-budget result tables
 figures/              Plots for the main study and timing pilots
 scripts/              Reproducible analysis and plotting scripts
 docs/                 Problem definition, benchmark design and study protocols
 reports/              Consolidated research report in Markdown, PDF and DOCX
 references.bib       BibTeX references
```

See the README in each major folder for a precise file guide. [`metadata/archive_manifest.csv`](metadata/archive_manifest.csv) records raw archive sizes, run counts, and SHA-256 hashes.

## Research limitations and interpretation

- All benchmark instances are synthetic; no real embedded application workload or physical platform was measured.
- The objective is additive and area-constrained. It is not a schedule or end-to-end latency measure.
- Algorithm rankings depend on task size, evaluation budget, and benchmark profile.
- Exact optimality references are available only for 12-task instances.
- The main inference uses 20 independent held-out graph skeletons per task size. Nine profile variants and repeated stochastic runs are not treated as independent graph samples.
- The recorded timing measurements are from one Windows host and one Python environment. They should not be generalized to other machines.
- CPU-time and wall-time findings are from small calibration pilots; no confirmatory time-budget comparison is reported.
- A scheduling-aware model, measured platform costs, energy or power constraints, and risk-aware optimization are not implemented.

These limitations define the scope of the conclusions; they do not invalidate the controlled comparison for the stated synthetic model.

## References

The main literature reviewed for the study is listed in [`references.bib`](references.bib) and summarized in the consolidated report. Key references include surveys of HW/SW co-design, early partitioning formulations, GA/PSO methods, graph-partitioning heuristics, tabu-based search, and specialized local-search methods.
