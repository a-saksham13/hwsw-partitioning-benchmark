# Reproducible Benchmarking for Hardware/Software Partitioning

This repository contains a research framework for comparing algorithms that decide which parts of an embedded application should run in software or dedicated hardware. It includes two related but deliberately separate benchmark problems, frozen synthetic task-graph datasets, optimization and scheduling algorithms, exact small-instance references, experiment records, statistical analyses, and reproducibility material.

The central research question is **how algorithm performance changes with the problem being solved, the size and structure of the application, and the amount of computation available**.

![Overview of the two benchmark tracks](figures/models/two_track_overview.png)

## Research design

An application is represented as a directed acyclic graph (DAG). Each node is a task, and each directed edge means that one task depends on the output of another. The project studies two different ways of turning that application graph into a hardware/software design.

### Track A — area-constrained additive-cost partitioning

Track A decides whether each task runs in software or hardware. Hardware may execute a task at a lower estimated cost, but each hardware task consumes part of a fixed area budget. A communication penalty is added when a dependency connects tasks assigned to different platforms.

The objective is the sum of task implementation costs and boundary-crossing communication penalties:

$$
\min \sum_{i\in V}\big[(1-x_i)t_i^{SW}+x_i t_i^{HW}\big]
+\sum_{(i,j)\in E}c_{ij}|x_i-x_j|
$$

subject to the hardware-area limit:

$$
\sum_{i\in V}a_i x_i\leq A_{\max},\qquad x_i\in\{0,1\}.
$$

Here, `x = 0` means software and `x = 1` means hardware. The DAG determines which tasks communicate, but Track A does **not** schedule tasks in time. Its objective is an additive cost measure, not end-to-end latency or makespan.

![Track A area-constrained partitioning model](figures/models/track_a_additive_cost_model.png)

The expanded Track A suite contains **675 instances** across five graph families, three task sizes (12, 40 and 100), three communication profiles, three area profiles and five independent graph replicates. Each graph skeleton appears in nine paired communication/area conditions. These nine variants are related observations, not nine independent graphs. There are 25 independent graph skeletons per task size in the full suite.

The suite has exact exhaustive references for all **225 twelve-task instances**. The larger instances do not have proven exact references in this release.

The nine algorithm variants are Random Search, Simulated Annealing, Genetic Algorithm (GA), Binary Particle Swarm Optimization (BPSO), Greedy Improvement, original Tabu Search, diversified Tabu Search, an area-constrained FM-style partition refiner, and Iterated Hill Climbing.

### Track B — scheduling-aware partitioning

Track B includes execution order and resource use. The initial architecture has one non-preemptive CPU core and one FPGA fabric with a shared area capacity. Each task is assigned to the CPU or FPGA and scheduled subject to DAG dependencies. FPGA tasks may overlap when their combined area fits; CPU tasks cannot overlap. A dependency crossing between the CPU and FPGA adds a fixed communication delay.

The objective is to minimize the finish time of the entire application:

$$
\min C_{\max},\qquad C_{\max}=\max_i f_i.
$$

![Track B CPU and FPGA scheduling architecture](figures/models/track_b_architecture.png)

The Track B v1 suite contains **240 instances** across four graph families, three task sizes (6, 12 and 20), two communication profiles, two FPGA-area profiles and five independent graph replicates. Each graph skeleton has four paired profile variants, giving 20 independent graph skeletons per task size and 60 overall. All **80 six-task instances** have exhaustive exact references.

Track B compares List Scheduling, a HEFT-inspired scheduler, GA and Tabu Search. The HEFT method is adapted to the project's single-CPU / cumulative-area FPGA model; it is not a verbatim implementation of every feature in the original HEFT algorithm.

Track B v1 uses fixed communication delays as precedence lags. It does not model a contended communication bus, DMA scheduling, multiple CPU cores, FPGA reconfiguration, power, or measured physical-platform execution times.

## Main experimental evidence

The project preserves raw run-level records separately from summary tables. The JSONL records and the frozen instance files are the source data; CSV summaries, statistical tables and figures are derived outputs.

### Track A results

The evaluation-budget comparison contains **286,200 records** across the original five-algorithm study, the local-search additions and the diversified Tabu follow-up. Its confirmatory summaries group the paired profile variants by graph skeleton and exclude the five calibration skeletons per task size, leaving 20 independent skeletons and 180 instances per size for held-out inference.

The final wall-time comparison contains **356,400 records** across nine algorithm variants, three wall-time budgets (50 ms, 200 ms and 800 ms), three task sizes and the same 180-instance held-out subset. Seven stochastic algorithms use 30 runs; the two deterministic algorithms use five timing repetitions. The primary clock is elapsed wall time measured with `perf_counter_ns`. Process CPU-time readings on the recorded Windows host are coarse and are retained only as secondary diagnostics.

There is no single descriptive leader across all Track A sizes and budgets. The mean-rank leader and the lowest mean relative-gap method are not always the same. The nine cluster-aware omnibus tests are significant after correction, while the full pairwise table is needed to distinguish broad differences from leader-versus-runner-up claims.

![Track A mean algorithm ranks across sizes and wall-time budgets](research/evidence_synthesis/figures/track_a_mean_rank_heatmap.png)

The heatmap summarizes nine methods across three task sizes and three elapsed-time budgets. Lower ranks indicate better relative performance within each comparison.

![Track A algorithm ranks by task size under elapsed-time limits](figures/research_summary/track_a_wall_time_mean_rank_n100.png)

![Track A exact-optimum hit rates on twelve-task instances](figures/research_summary/track_a_exact_optimum_hit_rate_n12.png)

![Track A objective-evaluation throughput by task size](figures/research_summary/track_a_evaluation_throughput_by_size.png)

The exact-reference analysis is limited to twelve-task instances. For example, at 200 ms and 800 ms, the median solution reaches the proven optimum on every held-out instance for both Random Search and original Tabu Search. This is a per-instance median-run statement, not a claim that every stochastic run reaches the optimum.

A separate Tabu diversification experiment found that the diversified version produces more distinct final assignments on larger graphs, but that increased diversity does not reliably improve solution quality. The original Tabu Search remains a useful baseline and is retained separately.

### Track B results

The complete Track B experiment contains **43,680 records** across 240 instances and three objective-evaluation budgets (100, 500 and 2,000). GA and Tabu Search use 30 repetitions for each instance and budget. List Scheduling and HEFT are one-pass, budget-independent methods: each is recorded once per instance and its result is reused across budget comparisons.

Tabu Search has the best descriptive mean rank on twelve- and twenty-task instances; GA and Tabu Search tie on six-task instances. On the 80 exact six-task instances, the median result reaches the proven optimum for all instances for both GA and Tabu Search. HEFT reaches the optimum on 76 of 80 median instance results, and List Scheduling on 72 of 80.

All nine cluster-aware omnibus comparisons are significant after correction. However, none of the 54 individual pairwise comparisons remains significant after the global Holm correction. The defensible finding is that the algorithm performance distributions differ overall and Tabu Search is a strong descriptive performer on larger Track B instances; the analysis does not establish a corrected pairwise win over GA or the constructive baselines in every setting.

![Track B mean algorithm ranks across sizes and evaluation budgets](research/evidence_synthesis/figures/track_b_mean_rank_heatmap.png)

![Track B median runtime by algorithm and task size](research/evidence_synthesis/figures/track_b_runtime_by_budget.png)

![Track B mean algorithm ranks by task size and evaluation budget](figures/track_b/track_b_mean_rank_heatmap.png)

### Reading the results across tracks

The two tracks support the conclusion that algorithm performance is sensitive to the problem formulation, task-graph size and computational budget. Their numerical objectives must **not** be placed on a common scale: Track A reports an additive cost, while Track B reports makespan. The tracks also differ in architecture, suite families, task sizes, search encodings and budget units. They are not a controlled experiment in which only the objective function changes, so the results do not isolate a causal effect of formulation alone.

## Statistical approach

The benchmark generators deliberately reuse the same graph skeleton across multiple communication/area conditions. Those variants are paired conditions. For confirmatory comparisons, the independent unit is the underlying graph skeleton, not each JSON instance and not each repeated algorithm run.

The final comparisons use 20 independent graph skeletons per task size. Repeated stochastic runs are summarized within an instance, and paired profile variants are grouped before inference. Omnibus comparisons use cluster-aware Friedman permutation tests; pairwise comparisons use paired rank tests with Holm correction across the stated comparison family. Bootstrap intervals resample graph-skeleton clusters. Exact optimality gaps are reported only where an exact reference was actually generated and verified.

The evidence register in [`research/evidence_synthesis/EVIDENCE_AND_PROVENANCE.md`](research/evidence_synthesis/EVIDENCE_AND_PROVENANCE.md) records source archive hashes, suite manifests, exact-reference hashes and the study designs.

## Reproducing the project

Python 3.10 or later is required. The core problem models and heuristic algorithms use the Python standard library. Optional dependencies provide MILP solving and analysis/plotting; development dependencies provide testing and linting.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev,analysis,ilp]"
python -m pytest -q
```

A basic example is available at [`examples/quickstart.py`](examples/quickstart.py). A Track B example is available at [`examples/track_b_quickstart.py`](examples/track_b_quickstart.py).

The frozen instances and exact references are already included. For Track B, a complete experiment can be run with:

```bash
hwswbench-run-track-b \
  --suite-root instances/track_b_v1 \
  --output-dir /tmp/track_b_results \
  --algorithms list_scheduling heft genetic_algorithm tabu_search \
  --budgets 100 500 2000 \
  --runs 30 \
  --base-seed 20261113 \
  --reference-file references/track_b_exact_v1.json

hwswbench-analyze-track-b \
  --results-dir /tmp/track_b_results \
  --output-dir /tmp/track_b_analysis
```

Track A's evaluation-budget, process-CPU-time and wall-time modes are documented in [`docs/track-a-evaluation-budget-protocol.md`](docs/track-a-evaluation-budget-protocol.md), [`docs/track-a-process-cpu-time-study.md`](docs/track-a-process-cpu-time-study.md) and [`docs/track-a-wall-time-study.md`](docs/track-a-wall-time-study.md). Track B's model, methods and benchmark settings are documented in [`docs/track-b-problem-formulation.md`](docs/track-b-problem-formulation.md), [`docs/track-b-benchmark-suite-v1.md`](docs/track-b-benchmark-suite-v1.md) and [`docs/track-b-algorithms-and-benchmarking.md`](docs/track-b-algorithms-and-benchmarking.md).

The full experiment commands are also described in [`experiments/README.md`](experiments/README.md). Full-scale research experiments are not part of the automated test suite.

## Repository map

| Location | Contents |
|---|---|
| `src/hwswbench/` | Track A and Track B models, algorithms, evaluators, experiment runners and analysis tools |
| `tests/` | Automated checks for model correctness, feasibility, algorithms, experiment records and analysis |
| `instances/` | Frozen Track A core/expanded suites and Track B v1 suite |
| `references/` | Exhaustive exact references for the supported small-instance subsets |
| `results/track_a/` | Track A raw archives, calibration pilots, confirmatory results and summaries |
| `results/track_b/` | Full Track B experiment archive and analysis outputs |
| `validation/` | Development and software-validation smoke records, clearly separated from research results |
| `figures/` | Curated plots and model diagrams used by the documentation |
| `research/evidence_synthesis/` | Cross-track summary, evidence tables and provenance register |
| `reports/` | Earlier Track A report files and report index |
| `metadata/` | File hashes, benchmark asset inventory and release checks |
| `docs/`, `experiments/` | Problem definitions, benchmark design, methods and reproduction protocols |
| `scripts/` | Reusable Track A analysis and plotting scripts |
| `references.bib` | Selected literature used to position the work |

## Scope and limitations

- Both benchmark suites contain synthetic DAGs. The final studies do not validate the methods on an application-derived industrial workload or a physical CPU/FPGA implementation.
- Track A is an area-constrained additive-cost model, not a temporal scheduler.
- Track B v1 uses one CPU core, one FPGA fabric and fixed communication lags; shared-bus contention and DMA scheduling are outside its scope.
- The Track A FM-style method is an area-constrained adaptation, not a claim of exact reproduction of classic balanced graph-bisection FM. Track B's HEFT method is HEFT-inspired and adapted to the stated architecture.
- Search parameters represent selected configurations, not an exhaustive hyperparameter study for every algorithm.
- Exact references cover only the Track A twelve-task subset and Track B six-task subset.
- The confirmatory statistical sample is 20 independent graph skeletons per task size. Family-specific comparisons should be treated as exploratory unless they have adequate independent replication and a pre-specified analysis.
- Runtime measurements are machine- and environment-dependent. Track A's wall-time results were collected on the recorded Windows environment; process CPU-time resolution was too coarse for short deadlines.
- Two extreme host-pause records remain in the Track A wall-time raw archive and are explicitly flagged. A sensitivity analysis excluding them leaves the reported mean ranks unchanged. The cause cannot be determined from the recorded data.

## References

The selected research literature is listed in [`references.bib`](references.bib) and summarized in the research synthesis.
