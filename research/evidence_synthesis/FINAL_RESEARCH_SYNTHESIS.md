# Research synthesis: two HW/SW partitioning formulations

## Executive summary

This study developed and compared algorithms for two related but distinct hardware/software partitioning problems.

- **Track A** assigns tasks to software or hardware under a hardware-area limit. It minimizes an additive estimate consisting of task implementation costs and communication penalties on dependencies that cross the platform boundary.
- **Track B** assigns and schedules tasks on a small heterogeneous architecture consisting of one CPU core and one FPGA fabric. It minimizes the time at which the whole application finishes, subject to dependencies and resource limits.

The central finding is that **algorithm performance depends on the problem formulation, graph size and computational budget**. The numerical objective values from the two tracks are not comparable: Track A reports an additive cost, while Track B reports makespan.

The final Track A wall-time study contains 356,400 records across nine algorithm variants. The final Track B evaluation-budget study contains 43,680 records across four algorithms. Both final comparisons use 20 independent graph skeletons per task size and group paired profile variants before statistical inference.

## Research questions

1. How do partitioning and scheduling algorithms compare in solution quality and computational effort?
2. How do graph structure, task count and computational budget change the relative performance of algorithms?
3. How much can be concluded from repeated stochastic runs and multiple benchmark conditions derived from the same graph skeleton?

## Track A: area-constrained additive-cost partitioning

### Model

An application is a directed acyclic graph `G = (V, E)`. Each task has a software cost, a hardware cost and a hardware-area requirement. Each dependency edge has a boundary-crossing communication penalty. A binary variable `x_i` selects the platform (`0` for software, `1` for hardware):

$$
\min_{x}\; \sum_{i\in V}\big[(1-x_i)t_i^{SW}+x_i t_i^{HW}\big]
+\sum_{(i,j)\in E}c_{ij}|x_i-x_j|
$$

subject to:

$$
\sum_{i\in V}a_i x_i\le A_{\max},\qquad x_i\in\{0,1\}.
$$

The graph structure determines which communication penalties apply. The evaluator does not model start times, overlap, resource contention or completion time. This is an additive surrogate objective.

### Benchmark and algorithms

The expanded suite contains 675 instances across five graph families, task sizes 12/40/100, three communication profiles, three area profiles and five replicates. Each graph skeleton is reused across nine paired communication/area conditions. There are 25 independent graph skeletons per task size. Exhaustive exact references exist for all 225 twelve-task instances.

Nine algorithm variants are included: Random Search, Simulated Annealing, Genetic Algorithm, Binary Particle Swarm Optimization, Greedy Improvement, original Tabu Search, diversified Tabu Search, an area-constrained FM-style refiner, and Iterated Hill Climbing.

The combined evaluation-count archives contain 286,200 run records across the baseline portfolio, the local-search extensions and the diversified Tabu comparison. These archive groups use different portfolio sizes and study configurations; they are retained separately and should not be pooled as one single inferential experiment without accounting for those differences.

### Wall-time comparison

The final wall-time comparison contains 356,400 records. It covers 180 held-out instances per task size, 20 independent skeletons per size, nine algorithm variants, and budgets of 50 ms, 200 ms and 800 ms. Seven stochastic algorithms use 30 repetitions; Greedy Improvement and FM-style partitioning use five timing repetitions.

The algorithm with the lowest mean cluster rank is not always the algorithm with the lowest mean relative gap:

| Tasks | Budget | Lowest mean-rank method(s) | Lowest mean relative-gap method(s) |
|---:|---:|---|---|
| 12 | 50 ms | Original Tabu Search | Original Tabu Search |
| 12 | 200 ms | Random Search / original Tabu Search | Random Search / original Tabu Search |
| 12 | 800 ms | Random Search / original Tabu Search | Random Search / original Tabu Search |
| 40 | 50 ms | Diversified Tabu Search | FM-style |
| 40 | 200 ms | Diversified Tabu Search | Original Tabu Search |
| 40 | 800 ms | Diversified Tabu Search | Original Tabu Search |
| 100 | 50 ms | Simulated Annealing | Simulated Annealing |
| 100 | 200 ms | Genetic Algorithm | Genetic Algorithm |
| 100 | 800 ms | Diversified Tabu Search | FM-style |

These are descriptive leaders, not automatic pairwise superiority claims. All nine cluster-aware omnibus tests are significant after Holm correction, with Kendall's W approximately 0.608–0.928. Across 324 global pairwise rank contrasts, 185 remain significant after the global Holm correction. The complete pairwise table is needed to interpret which algorithms differ.

### Exact references and timing

On the held-out twelve-task subset, the median solution reaches the proven optimum for every instance at 200 ms and 800 ms for both Random Search and original Tabu Search. These are per-instance median-solution hit rates, not claims that every individual stochastic run is optimal. No proven-optimality claim is made for 40- or 100-task instances.

Evaluation throughput falls as graph size increases. Equal elapsed time therefore permits substantially fewer objective evaluations on larger graphs. This is why evaluation-count and wall-time budgets are treated as separate experimental protocols.

Two extreme twelve-task wall-time records are retained and flagged. They report approximately 348.6 seconds and 8,714.2 seconds against sub-second requested budgets while showing very little process CPU time. The data are consistent with host/process suspension or an external stall, but the exact cause cannot be established. Excluding the two records leaves the reported mean ranks unchanged.

### Search diversity

The diversified Tabu variant returns more distinct final assignments on larger graphs. That greater diversity does not consistently improve solution quality. In the held-out direct comparison, original Tabu Search is better on the 100-task instances at the lower evaluation budget; the higher-budget difference is borderline after correction. Diversity is therefore reported as a search diagnostic, not as a proxy for solution quality.

## Track B: scheduling-aware partitioning

### Model

Track B uses one non-preemptive CPU core and one FPGA fabric with a cumulative active-area limit. Every task is assigned to one execution domain and scheduled subject to DAG precedence. CPU tasks cannot overlap. FPGA tasks may overlap while their combined active area fits the capacity. A dependency crossing between CPU and FPGA adds a fixed communication lag.

The objective is:

$$
\min C_{\max},\qquad C_{\max}=\max_i f_i.
$$

The v1 communication model adds a fixed precedence lag; it does not schedule a shared bus or DMA engine. The model also excludes multiple CPU cores, dynamic FPGA reconfiguration, power and measured physical-platform costs.

### Benchmark and algorithms

The frozen suite contains 240 instances across four graph families, task sizes 6/12/20, two communication profiles, two FPGA-area profiles and five replicates. Four paired profile variants share each graph skeleton, yielding 20 independent skeletons per size and 60 overall. Exhaustive exact references exist for all 80 six-task instances.

The four compared methods are List Scheduling, a HEFT-inspired scheduler, Genetic Algorithm and Tabu Search. The HEFT-inspired method is adapted to the single-CPU/cumulative-area FPGA architecture. GA and Tabu Search search over task mapping and priority decisions and use the same serial schedule generation scheme and canonical makespan evaluator.

The full experiment contains 43,680 records. GA and Tabu Search use 30 repetitions per instance and budget at 100, 500 and 2,000 objective evaluations. List Scheduling and HEFT are one-pass, budget-independent methods. Each is recorded once per instance and reused across the budget comparisons.

### Results

Tabu Search has the best descriptive mean rank at 12 and 20 tasks. GA and Tabu Search tie for best mean rank at six tasks. On six-task instances, the median result reaches the proven optimum for all 80 instances for both GA and Tabu Search; HEFT does so for 76 of 80 and List Scheduling for 72 of 80.

All nine cluster-aware omnibus Friedman tests are significant after Holm correction, with Kendall's W approximately 0.17–0.23. None of the 54 individual pairwise comparisons remains significant after global Holm correction. The results support overall differences between algorithm performance distributions and a descriptive advantage for Tabu Search on larger Track B instances, but they do not establish a corrected pairwise win over GA or the constructive baselines in every setting.

Constructive methods are very fast in the recorded environment (median runtimes below approximately 0.6 ms). For 20-task instances at 2,000 evaluations, median runtimes are approximately 0.740 seconds for GA and 0.861 seconds for Tabu Search. Runtime values are environment-specific.

## Cross-track interpretation

The two tracks show why the mathematical problem definition matters. Track A chooses task locations to balance task implementation costs, area and boundary penalties. Track B additionally chooses when tasks execute and must account for precedence, CPU serialization and FPGA concurrency. As a result, the same algorithm name does not imply the same search representation, neighbourhood or evaluation function across tracks.

The rankings are consistent with formulation sensitivity: different methods lead in different settings, and the preferred Track A methods are not identical to the Track B leaders. However, the two tracks are not a controlled experiment in which only the objective function changes. They also differ in architecture, task sizes, benchmark families, search encodings, decoders and budget semantics. The evidence therefore does not isolate a causal effect of the formulation alone.

Track A objective values must not be numerically compared with Track B makespans or pooled in a joint statistical test.

## Statistical design

For each task size, the final confirmatory comparisons use 20 independent graph skeletons. Multiple communication/area variants generated from one skeleton are paired conditions. Repeated stochastic runs are summarized within an instance, and the paired profile variants are grouped before inferential testing. This avoids treating correlated conditions as independent graph draws.

Omnibus tests use cluster-aware Friedman permutation procedures. Pairwise comparisons use paired rank tests with Holm correction across the stated family of contrasts. Bootstrap intervals resample independent graph-skeleton clusters. Exact optimality gaps are reported only where a matching exact reference exists.

## Limitations

- Both suites are synthetic DAG benchmarks; no application-derived industrial workload or physical CPU/FPGA implementation was evaluated.
- Track A is an additive-cost abstraction, not an end-to-end scheduler.
- Track B has one CPU core, one FPGA fabric and fixed communication precedence lags; it does not model bus contention or DMA scheduling.
- The FM-style and HEFT-inspired methods are adaptations to the project models, not claims of exact reproduction of every feature in the named classical methods.
- Algorithm parameters are selected configurations, not exhaustive per-method hyperparameter optimization.
- Exact references are limited to Track A twelve-task instances and Track B six-task instances.
- The independent statistical sample is 20 graph skeletons per task size in the final studies. Family-specific patterns are exploratory unless supported by separately powered tests.
- Track A runtime results are specific to the recorded Windows environment. The process CPU-time clock is coarse at short durations; elapsed wall time is the primary timing measure.

## Evidence and reproducibility

The raw archives, derived analysis files, and plots are kept under [`../../results/`](../../results/README.md). The exact source-artifact and benchmark hashes are listed in [`EVIDENCE_AND_PROVENANCE.md`](EVIDENCE_AND_PROVENANCE.md). Machine-readable summary tables and selected source analyses are in this directory and its `evidence/` subfolders.
