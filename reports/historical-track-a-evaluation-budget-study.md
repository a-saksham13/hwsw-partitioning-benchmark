> **Historical report notice (11 November 2026).** This report documents an earlier Track A evaluation-budget snapshot. It predates the final Track A wall-time comparison and the completed Track B scheduling study. Its statements about pending experiments describe the state at the date of this report and are not current project conclusions. The completed cross-track findings are in [`research/evidence_synthesis/FINAL_RESEARCH_SYNTHESIS.md`](../research/evidence_synthesis/FINAL_RESEARCH_SYNTHESIS.md).

---
title: "Reproducible Benchmarking of Heuristics for Hardware/Software Partitioning"
subtitle: "Consolidated research report and experimental record"
date: "11 November 2026"
---

**Project scope:** Track A area-constrained additive-cost HW/SW partitioning  
**Research period consolidated:** August-November 2026  
**Final experimental snapshot:** 11 November 2026  
**Status:** The main evaluation-budget comparison and two timing-calibration pilots are complete. A confirmatory time-budget comparison and the scheduling-aware Track B model have not been completed.

---

# Abstract {.unnumbered}

Hardware/software (HW/SW) partitioning assigns application tasks to software processors or dedicated hardware accelerators while balancing execution cost, communication overhead, and hardware resource constraints. A broad range of exact and heuristic methods has been studied, but comparisons can be difficult to interpret when studies use different problem formulations, benchmark instances, parameter settings, and stopping budgets. This project developed a reproducible benchmark and evaluated nine algorithm variants under one explicit area-constrained additive-cost formulation.

The expanded benchmark contains 675 synthetic task-graph instances spanning five graph families, three task sizes (12, 40, and 100 tasks), five independent graph replicates per family and size, three communication profiles, and three hardware-area profiles. The main evaluation-budget comparison contains 286,200 run records across nine algorithm variants. An earlier 12-task pilot contributes 21,780 additional records. Two separate timing-calibration pilots contribute 1,215 process-CPU-time records and 1,395 elapsed wall-time records. Across these four research study groups, the repository preserves 310,590 run records. Stochastic methods in the main evaluation-budget study were run 30 times per instance and budget; deterministic methods were run once. Objective-evaluation budgets were scaled by task count.

All main-study archives passed integrity checks. The confirmatory evaluation-budget comparison excludes five graph skeletons per task size used for Tabu-diversification calibration, leaving 180 instances grouped into 20 independent graph-skeleton clusters per size. Cluster-aware omnibus tests detected algorithm effects at every size-budget combination. The strongest method varied with problem size and budget: FM-style partitioning ranked first at 12 tasks/120 evaluations and 40 tasks/1,000 evaluations, while GA ranked first at 12 tasks/300, 40 tasks/400, and both 100-task budgets. Several top-pair differences were not statistically distinguishable after correction. Diversified Tabu Search substantially increased assignment diversity on larger instances but did not demonstrate a consistent objective-quality improvement over the original Tabu Search.

The project contributes a controlled, auditable comparative study for this specific synthetic Track A model. It does not claim a universal ranking, a measured CPU/FPGA implementation, or a complete scheduling-aware co-design model.

**Keywords:** hardware/software partitioning, embedded systems, metaheuristics, reproducible benchmarking, graph partitioning, Tabu Search, genetic algorithms, statistical comparison.

---

# Project motivation and research objective

HW/SW partitioning determines which parts of an embedded application should be implemented in programmable software and which should be implemented as dedicated hardware. Hardware implementations may reduce task execution time but consume a limited hardware resource budget; software implementations preserve flexibility but may be slower. Data transfers between hardware and software introduce additional costs.

The initial project explored two possible research directions:

1. **Reproducible benchmarking and fair algorithm comparison.** Build a common benchmark suite, evaluator, parameter record, seed policy, evaluation budget, and statistical-analysis pipeline for representative HW/SW partitioning heuristics.
2. **Measurement-calibrated and risk-aware partitioning.** Extend the optimization model to include measured platform costs, uncertainty, and risk-sensitive decisions.

The project selected the first direction. This choice produced a tractable course-scale contribution with reusable code and raw experimental evidence. The measurement-calibrated direction was retained as a possible future extension but was not implemented.

The project does not claim that algorithm benchmarking in HW/SW partitioning is absent from the literature. Earlier work compared ILP, GA, PSO, ACO, local search, and other metaheuristics on particular formulations and benchmark sets [2-8]. The narrower contribution here is a reproducible comparison across a frozen synthetic suite, multiple graph sizes and profiles, paired stochastic seeds, a common evaluator, explicit evaluation budgets, and cluster-aware statistical analysis. Results are reported as evidence about this benchmark and formulation, not as universal properties of the algorithm families.

## Research questions

The completed Track A experiments address the following questions:

- **RQ1 - Algorithm ranking:** How do the implemented algorithms compare under the same Track A objective and evaluation budget?
- **RQ2 - Scale sensitivity:** Do rankings change as task graphs grow from 12 to 40 and 100 tasks?
- **RQ3 - Structural sensitivity:** How do communication intensity, hardware-area availability, and graph family relate to algorithm performance?
- **RQ4 - Budget sensitivity:** How does increasing the objective-evaluation allowance change solution quality and convergence?
- **RQ5 - Search diversity:** Does the diversified Tabu Search variant improve on the original Tabu Search in objective quality, assignment diversity, or runtime?

A further question - which algorithm is best under equal time budgets - remains open. The repository contains process-CPU-time and elapsed wall-time calibration pilots, but not a confirmatory time-budget comparison over the held-out graph skeletons.

---

# Literature context

The papers that motivated the project demonstrate that HW/SW partitioning is not a single universal optimization model. Formulations differ in whether they minimize execution cost, makespan, hardware cost, or multiple objectives, and in how they represent resource limits and communication. Hou, Yan, and He survey partitioning models, solution algorithms, and algorithm parallelization [1]. Arató et al. formulate real-time and cost-constrained variants, establish NP-hardness for general cases, and study ILP and GA approaches [2].

The algorithm literature also motivated a portfolio rather than a single-method study:

- **Exact methods:** ILP and branch-and-bound can provide optimal references on tractable instances. Mann, Orbán, and Arató describe a branch-and-bound method with LP-based bounds and inference techniques [6].
- **Population-based heuristics:** GA and PSO are common approaches; Bhattacharya et al. compare PSO with ILP, GA, and ACO on published benchmarks [3].
- **Multi-objective methods:** Nath and Datta formulate a JPEG encoder case study as a multi-objective HW/SW partitioning problem and use a binary GA [4]. This differs from the single-objective Track A model used here.
- **Graph-partitioning refinements:** Mann, Orbán, and Farkas systematically examine Kernighan-Lin variants and their applicability to HW/SW partitioning [5].
- **Tabu and memetic search:** Lin, Zhu, and Ali combine tabu search, adaptive penalty handling, path relinking, and population updating [7]. The standalone Tabu Search in this project is not a reproduction of that full method.
- **Specialized local search:** Tian et al. reformulate a HW/SW problem as a minimum-weight dominating-set problem and introduce HSLS, reporting results on 96 classic instances [8]. Its formulation and objective differ from Track A, so its reported rankings are not directly comparable to this project.

These references establish that the selected algorithm families have meaningful precedent. They also reinforce a central methodological requirement: comparisons should state the exact formulation and must not transfer rankings from one formulation to another without validation.

## Positioning and limits of the contribution

The project is best described as a **reproducible comparative benchmark study**, not as a new general theory of HW/SW partitioning. Its strengths are the frozen synthetic suite, consistent objective evaluation, algorithm and parameter metadata, paired stochastic runs, independent graph-skeleton grouping, and preserved raw JSONL archives. Its principal limitations are synthetic-only instances, a simplified additive objective, fixed algorithm configurations, no equal-time budget, and no real platform measurements.

---

# Track A problem formulation

Track A models the assignment of each task in a task graph to software or hardware. Let the task graph be a directed acyclic graph (DAG) $G=(V,E)$. Each task $i\in V$ has:

- software execution cost $t_i^S$;
- hardware execution cost $t_i^H$;
- hardware area requirement $a_i$.

Each dependency edge $(i,j)\in E$ has a hardware/software boundary communication cost $c_{ij}$. Define a binary assignment variable:

$$
x_i\in\{0,1\},\qquad x_i=0\;\text{for software},\quad x_i=1\;\text{for hardware}.
$$

The objective is:

$$
\min_{x}\; \sum_{i\in V}\left[(1-x_i)t_i^S+x_i t_i^H\right] + \sum_{(i,j)\in E}c_{ij}|x_i-x_j|.
$$

The hardware-area constraint is:

$$
\sum_{i\in V}a_i x_i\leq A_{\max},\qquad x_i\in\{0,1\}.
$$

The first term sums implementation-dependent task costs. The second term adds communication cost when an edge crosses the hardware/software boundary. The hardware-area budget is a hard feasibility constraint. The common evaluator returns execution cost, communication cost, total objective, used hardware area, and feasibility.

## What Track A captures

Track A captures a discrete assignment decision, the difference between software and hardware task costs, a boundary communication penalty, and a shared hardware-area capacity. Because the same evaluator is used by all heuristics, differences in objective values arise from their search procedures and their fixed parameters under this model.

## What Track A does not capture

The additive objective is **not end-to-end execution time or makespan**. It does not schedule tasks over time, model CPU serialization, model FPGA resource overlap, model shared-bus contention, include reconfiguration overhead, or use measured CPU/FPGA execution times. The DAG describes task dependencies and graph structure, but the objective does not perform a precedence-constrained schedule. Therefore, the results should be described as additive-cost partitioning results, not as measured system-speedup or real-time scheduling results.

---

# Benchmark suite and experimental design

## Expanded synthetic suite

The expanded suite contains 675 frozen instances:

| Design factor | Levels |
|---|---|
| Graph families | chain, fork-join, layered, sparse-random, dense-random |
| Task counts | 12, 40, 100 |
| Independent graph replicates | 5 per family and task size |
| Communication profiles | compute-dominant, balanced, communication-dominant |
| Hardware-area profiles | tight, moderate, loose |
| Profile variants per graph skeleton | 3 × 3 = 9 |
| Instance files per task size | 5 families × 5 replicates × 9 = 225 |
| Total frozen instance files | 675 |
| Underlying graph skeletons | 5 families × 5 replicates × 3 sizes = 75 |

The task costs and underlying graph skeleton are reused across the nine communication/area profile variants for each family, task size, and replicate. Those nine variants are paired experimental conditions, not nine independent graph samples.

The suite manifest SHA-256 shared by the three experimental releases is:

`c18448382f4c171ef498003e74b7969d0831d5e1bb96c6bb580ce99701506d97`

## Evaluation budgets and repetitions

| Task count | Objective-evaluation budgets | Stochastic repetitions |
|---:|---:|---:|
| 12 | 120, 300 | 30 |
| 40 | 400, 1,000 | 30 |
| 100 | 1,000, 2,500 | 30 |

The budgets scale approximately with task count. Stochastic algorithms receive paired seeds derived from the same base seed, instance identity, and run index. Deterministic algorithms are run once per instance and budget rather than producing artificial duplicate repetitions.

The primary budget is the number of calls to the canonical objective evaluator. This is a reproducible oracle-call budget, not a complete count of all internal algorithm operations. Runtime is recorded as an additional metric, but it is not an equal-time stopping condition.

## Exact reference solutions

All 225 twelve-task instances have exact references generated by exhaustive enumeration over the $2^{12}=4096$ assignments. These allow optimality-gap measurements at 12 tasks. No exhaustive exact references were generated for the 40-task and 100-task batches. The larger-instance comparisons are therefore relative to the best observed algorithm on each instance, not to a proven global optimum.

## Independent statistical units and calibration exclusion

There are 25 independent graph skeletons per task size in the full suite. diversified Tabu parameter calibration used replicate `r00` for each family and task size. To avoid using calibration skeletons in confirmatory comparisons, all nine paired communication/area variants for those five skeletons are excluded at each task size:

- excluded: 5 skeletons × 9 variants = 45 instance files per size;
- retained: 180 instance files and 20 independent graph skeletons per size;
- retained graph families: four independent replicates per family and size.

The same held-out instance set is used for all nine algorithm variants. This avoids giving diversified Tabu a different test set from the earlier methods.

---

# Algorithm portfolio

The final evaluation-budget comparison includes nine algorithm variants. Five establish a broad baseline portfolio: Random Search, Simulated Annealing, Genetic Algorithm, Binary Particle Swarm Optimization, and Greedy Improvement. Three additional methods extend the local-search portfolio: original Tabu Search, area-constrained FM-style partition refinement, and Iterated Hill Climbing. A separately named diversified Tabu Search variant tests whether a bounded exchange neighbourhood and seeded near-tie selection increase the variety of final assignments.

All methods use the same Track A objective and final-solution feasibility checker. Stochastic algorithms use paired seeds and 30 repetitions per instance/budget in the main evaluation-budget comparison. Deterministic methods are run once. The FM-style method is an area-constrained adaptation with single-task moves and best-prefix retention; it is not presented as a direct implementation of a textbook balanced-bisection method. The diversified Tabu variant retains the original Tabu algorithm as a separate baseline and adds up to 12 sampled hardware/software exchange moves when the admissible one-bit neighbourhood has no improving move, plus seeded selection among moves within a 0.05% relative near-tie window.

The diversified Tabu defaults were selected using a small calibration sample. All nine paired profile variants associated with the five calibration graph skeletons per task size were excluded from the held-out confirmatory comparison. The full algorithm descriptions, parameters, and exclusion identifiers are included in `docs/`.

# Archive integrity and reproducibility checks

The three raw result archives contain:

| Source archive | Algorithms included | Records |
|---|---|---:|
| `evaluation_budget_baseline_runs.zip` | Random Search, SA, GA, BPSO, Greedy | 163,350 |
| `evaluation_budget_local_search_additions.zip` | Tabu Search, FM-style, Iterated Hill Climbing | 82,350 |
| `evaluation_budget_tabu_diversification.zip` | Diversified Tabu Search | 40,500 |
| **Total** | **9 algorithm variants** | **286,200** |

Each task size contributes 95,400 records across the three source archives. Independent validation of the raw JSONL archives confirmed:

- all nine batch metadata files are marked completed;
- parsed record counts match each batch's metadata;
- 286,200 records are present, with no failed records;
- all final assignments are feasible and all objective values are finite;
- no run exceeds its configured objective-evaluation budget;
- no duplicate run identities occur within a source archive;
- all 675 instance hashes match across the three source archives;
- the suite manifest hash is identical across all sources;
- all 40,500 stochastic seed groups have consistent seeds across the stochastic algorithm variants.

The experiment metadata identify the same Windows 11 / AMD64 host, an Intel Family 6 Model 154 processor identifier, 12 logical CPUs, and CPython 3.14.4. The baseline-archive metadata record SciPy 1.18.1; the other evaluation-budget archives do not record a SciPy version. Runtime comparisons are consequently descriptive and should not be presented as a fully controlled equal-CPU-time study.

---

# Statistical methodology

## Instance-level aggregation

For each instance, algorithm, and budget, stochastic runs are reduced to the median objective. Deterministic algorithms contribute their single recorded objective. The median is used for ranking to reduce sensitivity to unusually poor or unusually good stochastic runs. Run-level standard deviation, runtime, candidate feasibility, and assignment diversity are retained in separate summaries.

For each instance, the algorithms are ranked by median objective (lower is better). The objective ratio to the best observed median objective on that instance is also computed:

$$
\rho_{i,a}=\frac{f_{i,a}}{\min_b f_{i,b}}.
$$

A ratio of 1 means the algorithm matched the best observed method on that instance. This ratio is an empirical comparison reference, not a proven optimum except where an exact reference is separately available.

## Cluster-level aggregation

The nine profile variants associated with one graph skeleton are averaged before inference. The inferential unit is therefore the independent graph skeleton, not the individual profile instance or stochastic run. The main held-out comparison uses 20 graph skeletons per task size.

## Omnibus tests

A Friedman rank statistic is calculated from cluster-averaged ranks. Its primary p-value is estimated using 50,000 within-skeleton algorithm-label permutations. Holm correction is applied across the six overall task-size/budget omnibus tests.

## Pairwise tests

Pairwise comparisons use two-sided paired Wilcoxon signed-rank tests on cluster-level relative objective ratios. Each task-size/budget stratum has 36 pairwise comparisons among nine algorithms. Adjusted p-values are reported both within each 36-comparison stratum and globally across all 216 overall pairwise comparisons.

## Direct Tabu Search comparison

The original and diversified Tabu variants are paired by instance, budget, run index, and seed. Per-run relative improvement is:

$$
I=100\times\frac{f_{\mathrm{original}}-f_{\mathrm{diversified}}}{|f_{\mathrm{original}}|}.
$$

Positive values favour the diversified variant. Run comparisons are averaged within each instance, then across the nine paired variants of each graph skeleton. The resulting 20 graph-skeleton values are tested with paired Wilcoxon signed-rank tests; p-values are Holm-adjusted across the six task-size/budget comparisons. Confidence intervals are percentile cluster-bootstrap intervals with 20,000 resamples.

## Interpretation rule

A significant omnibus result indicates that at least one algorithm differs; it does not show that every pair differs. Mean-rank differences are descriptive unless supported by a corrected pairwise test. Family/profile subgroup ranks are useful for diagnosing sensitivity but should not be treated as universal rankings.

---

# Consolidated results

## Overall algorithm rankings

The table gives mean rank across the 20 held-out graph skeletons; lower is better.

| Task size | Budget | Best-ranked method | Mean rank | Runner-up | Mean rank |
|---:|---:|---|---:|---|---:|
| 12 | 120 | FM-style | 3.58 | Original Tabu | 3.74 |
| 12 | 300 | Genetic Algorithm | 3.88 | Diversified Tabu | 3.92 |
| 40 | 400 | Genetic Algorithm | 3.59 | Simulated Annealing | 3.91 |
| 40 | 1,000 | FM-style | 2.86 | Genetic Algorithm | 3.59 |
| 100 | 1,000 | Genetic Algorithm | 2.72 | Simulated Annealing | 2.88 |
| 100 | 2,500 | Genetic Algorithm | 2.64 | FM-style | 3.91 |

The ranking changes with task size and budget. No single algorithm is best in every setting.

![Held-out algorithm ranks for 12-task instances](../figures/track_a/evaluation_budget/01_mean_ranks_n12.png)

![Held-out algorithm ranks for 40-task instances](../figures/track_a/evaluation_budget/01_mean_ranks_n40.png)

![Held-out algorithm ranks for 100-task instances](../figures/track_a/evaluation_budget/01_mean_ranks_n100.png)

## Omnibus statistical results

| Task size | Budget | Independent skeletons | Friedman rank statistic | Permutation p-value | Holm-adjusted p | Kendall W |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 120 | 20 | 40.85 | 0.00002 | 0.00012 | 0.255 |
| 12 | 300 | 20 | 40.48 | 0.00002 | 0.00012 | 0.253 |
| 40 | 400 | 20 | 19.88 | 0.00002 | 0.00012 | 0.124 |
| 40 | 1,000 | 20 | 60.93 | 0.00002 | 0.00012 | 0.381 |
| 100 | 1,000 | 20 | 46.22 | 0.00002 | 0.00012 | 0.289 |
| 100 | 2,500 | 20 | 35.10 | 0.00002 | 0.00012 | 0.219 |

The permutation p-value of 0.00002 is the Monte Carlo resolution floor: no permutation among 50,000 draws was as extreme as the observed statistic. It should be read as a bound at the chosen simulation resolution, not as a precisely estimated probability below 0.00002.

For the top-ranked versus runner-up method, the corrected pairwise comparisons are:

| Task size | Budget | Top pair | Holm p within 36-pair stratum | Holm p across all 216 pairs | Interpretation |
|---:|---:|---|---:|---:|---|
| 12 | 120 | FM-style vs Tabu | 0.350 | 1.000 | Not significant |
| 12 | 300 | GA vs diversified Tabu | 1.000 | 1.000 | Not significant |
| 40 | 400 | GA vs SA | 0.319 | 1.000 | Not significant |
| 40 | 1,000 | FM-style vs GA | 0.00483 | 0.03330 | Significant |
| 100 | 1,000 | GA vs SA | 0.0000687 | 0.000412 | Significant |
| 100 | 2,500 | GA vs FM-style | 0.0000687 | 0.000412 | Significant |

The full 216 pairwise comparisons and both Holm corrections are preserved in `analysis/heldout_pairwise_tests.csv`.

## Exact optimality on 12-task graphs

The 12-task set has exhaustive references. The following results are averaged over the 180 held-out instances. The gap is first computed per run relative to the exact optimum, then summarized using the median run gap per instance.

| Budget | Algorithm | Mean of instance median gaps | Median of instance median gaps | Mean per-instance exact-hit rate |
|---:|---|---:|---:|---:|
| 120 | FM-style | 0.910% | 0.000% | 73.9% |
| 120 | Original Tabu | 1.141% | 0.000% | 70.5% |
| 120 | Iterated Hill Climbing | 1.566% | 0.000% | 64.3% |
| 300 | Original Tabu | 0.287% | 0.000% | 82.6% |
| 300 | Genetic Algorithm | 0.354% | 0.000% | 77.8% |
| 300 | Diversified Tabu | 0.399% | 0.000% | 85.4% |
| 300 | FM-style | 0.595% | 0.000% | 76.7% |

The mean per-instance exact-hit rate is the fraction of runs hitting the proven optimum, averaged equally over instances. It is not the fraction of instances whose median run reached the optimum. The median instance-level gap is zero for many methods because at least half the runs on many instances reach the optimum.

![Exact optimality gaps on the 12-task held-out suite](../figures/track_a/evaluation_budget/03_n12_exact_optimality_gaps.png)

No equivalent optimality-gap claim is made for 40-task or 100-task instances.

## Convergence behaviour

Convergence traces use the held-out instances and the best-so-far objective checkpoints recorded by the runner. For 12-task cases, the y-axis is optimality gap to the proven optimum. For 40-task and 100-task cases, the y-axis is signed distance to the best final median objective among the compared methods; negative values mean a run's checkpoint has already beaten that cross-method final median. This is not an optimality gap.

![Convergence on 12-task instances](../figures/track_a/evaluation_budget/08_convergence_n12.png)

![Convergence on 40-task instances](../figures/track_a/evaluation_budget/08_convergence_n40.png)

![Convergence on 100-task instances](../figures/track_a/evaluation_budget/08_convergence_n100.png)

## Communication and area profile sensitivity

Profile-level ranks vary across settings. For example, at 100 tasks and 1,000 evaluations, GA ranks first in the balanced and compute-dominant communication profiles, while original Tabu and FM-style partitioning are close in the communication-dominant profile. At 40 tasks and 1,000 evaluations, FM-style ranks first overall and within all three communication profiles. These are profile-conditioned descriptive results; the complete tables are in `analysis/heldout_profile_ranks.csv`.

![Communication-profile ranks at 100 tasks](../figures/track_a/evaluation_budget/07_communication_profile_ranks_n100.png)

![Area-profile ranks at 40 tasks](../figures/track_a/evaluation_budget/07_area_profile_ranks_n40.png)

## Diversified versus original Tabu Search

The diversified variant substantially increases the number of distinct final assignments on larger instances:

| Task size | Budget | Original Tabu: mean unique assignments | Diversified Tabu: mean unique assignments |
|---:|---:|---:|---:|
| 12 | 120 | 1.32 | 1.33 |
| 12 | 300 | 1.66 | 1.52 |
| 40 | 400 | 1.01 | 2.16 |
| 40 | 1,000 | 2.41 | 6.69 |
| 100 | 1,000 | 1.00 | 7.45 |
| 100 | 2,500 | 1.00 | 10.37 |

However, diversity did not consistently translate into better objectives. The direct paired results are:

| Tasks | Budget | Mean improvement (%) | 95% cluster-bootstrap CI | Skeletons: new better / old better / tie | Holm p across six |
|---:|---:|---:|---:|---:|---:|
| 12 | 120 | -0.152 | [-0.414, 0.026] | 8 / 10 / 2 | 0.858 |
| 12 | 300 | -0.164 | [-0.360, 0.015] | 9 / 9 / 2 | 0.858 |
| 40 | 400 | -0.036 | [-0.085, 0.023] | 4 / 14 / 2 | 0.111 |
| 40 | 1,000 | +0.015 | [-0.059, 0.082] | 13 / 7 / 0 | 0.858 |
| 100 | 1,000 | -0.068 | [-0.135, -0.020] | 0 / 20 / 0 | 0.000011 |
| 100 | 2,500 | -0.089 | [-0.177, -0.022] | 4 / 16 / 0 | 0.053 |

Improvement is defined as original objective minus diversified objective, divided by original objective. Positive values favour the diversified version. The original method is significantly better at 100 tasks and 1,000 evaluations after correction across the six comparisons. At 100 tasks and 2,500 evaluations, the result narrowly misses the conventional 0.05 threshold after Holm correction. No stratum demonstrates a statistically significant quality improvement from the diversified variant after correction.

The diversified variant also has higher observed median runtime relative to the original: approximately 1.31-1.34× at 40 tasks, and around 1.03× at 100 tasks. The comparisons use recorded run elapsed times, not a fixed time budget.

![Assignment diversity comparison](../figures/track_a/evaluation_budget/04_tabu_assignment_diversity.png)

![Paired objective-quality difference](../figures/track_a/evaluation_budget/05_tabu_quality_difference.png)

**Tabu Search conclusion:** retain original Tabu Search as the stronger default for this benchmark. Keep diversified Tabu as an experimental variant that improves exploration diversity but does not show a consistent objective-quality gain.

## Runtime and candidate feasibility

Runtime summaries are retained per algorithm, task size, and evaluation budget. They are measured elapsed durations from the recorded experiment environment. Because the stopping condition was objective-evaluation count, runtime is a secondary descriptive metric. This comparison does not establish which method is best under equal time budgets; separate CPU-time and wall-time calibration pilots are summarized below.

The final solution from every run was feasible. Candidate feasibility rates vary because some methods evaluate infeasible intermediate candidates before selecting or repairing a final feasible solution. Candidate feasibility is therefore a search-behaviour diagnostic, not the final-solution success rate.

![Runtime versus relative solution quality](../figures/track_a/evaluation_budget/06_runtime_quality_n100.png)

## Earlier 12-task pilot

The initial pilot used 90 frozen 12-task instances formed from five graph families, two independent graph replicates per family, and nine paired communication/area variants per graph skeleton. It contains 21,780 successful run records and 4,542,750 optimizer objective evaluations. The five algorithms were evaluated at budgets of 120 and 300 objective calls, with 30 repetitions for stochastic methods and one run for deterministic Greedy Improvement. Because there were only 10 independent graph skeletons, this study is treated as a pilot. Genetic Algorithm had the best overall mean rank at both budgets in this early sample, but these observations are not a replacement for the expanded held-out comparison.

![Initial pilot performance profiles](../figures/track_a/early_pilot/performance_profiles.png)

## Time-budget calibration pilots

The project also tested two distinct time-budget modes. These studies were designed to validate clocks, observe deadline behaviour, and select practical budget values. Each used five selected `r00`, balanced-communication, moderate-area graph skeletons per task size. With only five skeletons per size, the results are descriptive calibration evidence rather than confirmatory algorithm comparisons.

### Process CPU-time pilot

The process-CPU-time pilot contains 1,215 records (405 per task size), using requested budgets of 0.01, 0.05, and 0.20 seconds. On the recorded Windows 11 / CPython 3.14.4 host, measured process CPU time advanced in effective 15.625 ms steps. There were 124 zero-CPU-time records, including short methods that performed nonzero objective evaluations. This clock behaviour makes the shortest limits unreliable on that host. The CPU-time results are therefore retained as a timing diagnostic, not used to claim an equal-CPU-time algorithm ranking.

![Process CPU-time pilot ranks for 100-task instances](../figures/track_a/time_calibration/process_cpu_time/rank_vs_budget_n100.png)

### High-resolution elapsed wall-time pilot

The separate wall-time pilot contains 1,395 records (465 per task size), using 0.05, 0.20, and 0.80 second budgets. The primary `time.perf_counter_ns()` clock showed 100 ns observed increments. The maximum deadline overshoots were 14.81 ms for 12-task cases, 6.97 ms for 40-task cases, and 3.01 ms for 100-task cases. The CPU-time measurement remained coarse and is retained only as a secondary diagnostic.

The wall-time pilot supports retaining 0.05, 0.20, and 0.80 seconds as candidate budgets for a future held-out study. Its rankings are based on five skeletons per task size and should not be read as significant or general algorithm rankings. The full confirmatory time-budget experiment has **not** been run; its results are not included in this report.

![Elapsed wall-time pilot ranks for 100-task instances](../figures/track_a/time_calibration/wall_time/mean_rank_n100.png)

![Evaluations per second in the wall-time pilot](../figures/track_a/time_calibration/wall_time/evaluations_per_second_n100.png)

![12-task pilot runs reaching the proven optimum under elapsed-time budgets](../figures/track_a/time_calibration/wall_time/n12_optimum_hit_rate.png)

---

# Discussion

## There is no universal winner

The best mean rank changes with task size and budget. FM-style partitioning is strong on 12-task/120-evaluation and 40-task/1,000-evaluation settings. GA is strong at 12 tasks/300, 40 tasks/400, and both 100-task budgets. Pairwise statistics show that only some of the top-vs-runner-up comparisons remain significant after multiple-comparison correction. A defensible conclusion is therefore conditional: algorithm suitability depends on the task size, budget, and profile configuration in this synthetic model.

## The benchmark objective shapes the ranking

Track A's objective is additive. A method that finds good per-task implementation choices and boundary-cost trade-offs can score well without reasoning about task overlap, CPU serialization, precedence-constrained schedules, or resource contention. A different formulation could produce a different algorithm ranking. This is one reason Track B was proposed as a separate future track rather than blended into these results.

## More search diversity is not automatically better

The diversified Tabu experiment is a useful controlled case study. Its exchange neighbourhood and seeded near-tie selection increase the variety of assignments returned on large graphs, but this does not yield a statistically reliable objective improvement. At 100 tasks and the lower budget, the original Tabu implementation is better on all 20 held-out skeletons. Diversity should therefore be reported alongside objective quality, not treated as a surrogate for it.

## Evaluation counts and total computation differ

The main comparison standardizes objective-evaluator calls. Algorithms also perform internal operations such as population updates, ranking, tabu-list management, candidate generation, feasibility repair, and neighbourhood construction. Consequently, equal objective-evaluation counts do not imply equal total computational effort. The two time-budget pilots investigate timing behaviour, but their small calibration samples do not provide a confirmatory comparison under equal CPU or wall time.

---

# Threats to validity and limitations

1. **Synthetic-only data.** The suite contains generated DAGs, not measured industrial or application-derived task graphs.
2. **Simplified model.** Track A is an area-constrained additive-cost model, not a makespan, scheduling, power, or energy model.
3. **Fixed parameter settings.** The comparison is between the recorded configurations, not between optimally tuned representatives of every algorithm family.
4. **Limited graph replication.** The full suite has five skeleton replicates per family and size. The diversified Tabu confirmatory analysis has four per family after the calibration exclusion.
5. **Exact references only at 12 tasks.** The 40-task and 100-task results compare algorithms against each other, not against proven optimal solutions.
6. **Evaluation budget is not a complete compute budget.** Internal algorithm work is not fully represented by objective-call count.
7. **Single recorded hardware/software environment.** Runtime and clock-resolution observations are specific to the recorded Windows host and Python environment.
8. **Small timing pilots.** The CPU-time and wall-time calibration studies use five selected graph skeletons per task size. They are not confirmatory algorithm comparisons.
9. **No Track B results.** Scheduling-aware partitioning, makespan optimization, resource non-overlap, communication contention, and joint partition/schedule optimization remain unimplemented.
10. **Calibration exclusion.** Tabu-diversification calibration instances were excluded at the graph-skeleton level, including all paired profile variants. The same skeletons are also reserved from the proposed time-budget confirmatory design.

---

# Research conclusions and project status

The project has completed a reproducible evaluation-budget comparison of nine algorithm variants for one explicitly defined synthetic Track A problem. That comparison contains 286,200 records over 675 frozen instances. The repository also preserves the 21,780-record initial pilot and two timing-calibration pilots with 2,610 records combined. Across these four study groups there are 310,590 research run records. The confirmatory analysis treats paired profile variants and stochastic repetitions by aggregating to independent graph skeletons.

The main findings are:

- Algorithm rankings depend on graph size and evaluation budget; there is no universally best method in this study.
- FM-style partition refinement is particularly effective at 40 tasks and 1,000 evaluations, where it significantly outperforms GA in the held-out comparison.
- GA is strongest at 100 tasks, and significantly outperforms its runner-up in both tested budgets after correction.
- On 12-task instances, the original Tabu Search, GA, and FM-style method all achieve very small median-run gaps to exhaustive optimum references under the higher budget.
- Diversified Tabu Search increases solution diversity on larger instances but does not establish a consistent quality gain; the original Tabu Search remains preferable on the 100-task lower-budget setting.

## Final project status

| Area | Status |
|---|---|
| Track A mathematical model and evaluator | Implemented and tested |
| Core 270-instance synthetic suite | Frozen and included |
| Expanded 675-instance synthetic suite | Frozen and included |
| Exact references for 225 expanded-suite 12-task instances | Included |
| Nine evaluation-budget algorithm variants | Implemented and evaluated |
| Main evaluation-budget archives and cluster-aware analysis | Completed and validated |
| Initial 12-task pilot | Completed and included |
| Process-CPU-time budget mode and calibration pilot | Implemented; calibration pilot completed |
| High-resolution wall-time budget mode and calibration pilot | Implemented; calibration pilot completed |
| Confirmatory time-budget comparison on held-out skeletons | Not run |
| Scheduling-aware Track B | Proposed, not implemented |
| Measurement-calibrated and risk-aware cost model | Considered, not implemented |

The current research contribution is the synthetic Track A formulation, frozen benchmark suite, algorithm portfolio, evaluation-budget comparison, and timing-mode calibration evidence. The report does not present the unrun confirmatory time-budget experiment or Track B as completed work.

# Reproducibility and plotting instructions

The repository includes all three evaluation-budget raw ZIP archives, the raw initial pilot run records, both timing-pilot raw ZIP archives and extracted run-level data, standalone analysis scripts, derived CSV tables, figures, the benchmark implementation, frozen instance suites, exact references, and this report.

Install dependencies:

```bash
python -m pip install -r requirements-analysis.txt
```

Rebuild consolidated tables from the three raw archives:

```bash
python scripts/analyze_results.py \
  --m5 results/track_a/evaluation_budget/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/track_a/evaluation_budget/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/track_a/evaluation_budget/raw_archives/evaluation_budget_tabu_diversification.zip \
  --output-dir analysis \
  --permutations 50000
```

Build the convergence summary:

```bash
python scripts/analyze_convergence.py \
  --m5 results/track_a/evaluation_budget/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/track_a/evaluation_budget/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/track_a/evaluation_budget/raw_archives/evaluation_budget_tabu_diversification.zip \
  --analysis-dir analysis \
  --output analysis/heldout_convergence_summary.csv
```

Generate all figures:

```bash
python scripts/generate_plots.py \
  --analysis-dir analysis \
  --output-dir figures/track_a/evaluation_budget \
  --dpi 180
```

The analysis script reads the JSONL members directly from the ZIP files. The convergence script can read either ZIP archives or already-extracted result directories. The `--m5`, `--m6`, and `--m6-1` option labels are retained for compatibility with the analysis scripts; the archive filenames themselves are descriptive.

## Key analysis files

- `analysis/audit_summary.json`: archive integrity and pairing checks.
- `results/track_a/evaluation_budget/analysis/heldout_overall_ranks.csv`: all nine algorithms across six size-budget settings.
- `analysis/heldout_overall_omnibus_tests.csv`: permutation-based omnibus tests.
- `analysis/heldout_pairwise_tests.csv`: all 216 pairwise tests and Holm corrections.
- `analysis/n12_exact_optimality_heldout.csv`: exact optimality gaps and reference-hit rates.
- `analysis/tabu_direct_comparison_heldout.csv`: paired original-versus-diversified Tabu results.
- `analysis/tabu_assignment_diversity_heldout.csv`: distinct assignments across runs.
- `analysis/heldout_convergence_summary.csv`: held-out convergence curves.
- `analysis/heldout_profile_ranks.csv`: communication-, area-, and graph-family-conditioned ranks.

---

# References {.unnumbered}

[1] N. Hou, X. Yan, and F. He, “A survey on partitioning models, solution algorithms and algorithm parallelization for hardware/software co-design,” *Design Automation for Embedded Systems*, vol. 23, nos. 1-2, pp. 57-77, 2019. https://doi.org/10.1007/S10617-019-09220-7

[2] P. Arató, S. Juhász, Z. Á. Mann, A. Orbán, and D. Papp, “Hardware-software partitioning in embedded system design,” in *Proceedings of the IEEE International Symposium on Intelligent Signal Processing*, Budapest, Hungary, 2003, pp. 197-202. https://doi.org/10.1109/ISP.2003.1275838

[3] A. Bhattacharya, A. Konar, S. Das, C. Grosan, and A. Abraham, “Hardware software partitioning problem in embedded system design using particle swarm optimization algorithm,” in *Proceedings of the 2nd International Conference on Complex, Intelligent and Software Intensive Systems (CISIS)*, 2008, pp. 171-176. https://doi.org/10.1109/CISIS.2008.5

[4] P. K. Nath and D. Datta, “Multi-objective hardware-software partitioning of embedded systems: A case study of JPEG encoder,” *Applied Soft Computing*, vol. 15, pp. 30-41, 2014. https://doi.org/10.1016/j.asoc.2013.10.032

[5] Z. Á. Mann, A. Orbán, and V. Farkas, “Evaluating the Kernighan-Lin heuristic for hardware/software partitioning,” *International Journal of Applied Mathematics and Computer Science*, vol. 17, no. 2, pp. 249-267, 2007. https://doi.org/10.2478/v10006-007-0022-3

[6] Z. Á. Mann, A. Orbán, and P. Arató, “Finding optimal hardware/software partitions,” *Formal Methods in System Design*, vol. 31, pp. 241-263, 2007. https://doi.org/10.1007/s10703-007-0039-0

[7] G. Lin, W. Zhu, and M. M. Ali, “A tabu search-based memetic algorithm for hardware/software partitioning,” *Mathematical Problems in Engineering*, 2014, Article 103059. https://doi.org/10.1155/2014/103059

[8] X. Tian, D. Ouyang, H. Zhou, L. Jiang, and L. Zhang, “HSLS: An efficient local search algorithm for the hardware and software partitioning problem,” *Electronics Letters*, vol. 58, no. 21, pp. 789-791, 2022. https://doi.org/10.1049/ell2.12603
