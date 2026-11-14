# early twelve-task pilot pilot study: statistical comparison of HW/SW partitioning algorithms

**Project version:** 0.5.0  
**Analysis version:** research-analysis-v1.2  
**Benchmark:** `hwsw-partitioning-core-v1`  
**Pilot scope:** 12-task instances only  
**Status:** completed pilot; not the final benchmark study

## 1. Executive summary

This pilot evaluates five algorithms under the same Track A area-constrained additive-cost partitioning model:

- Random Search
- Simulated Annealing (SA)
- Genetic Algorithm (GA)
- Binary Particle Swarm Optimization (BPSO)
- Greedy one-bit-flip improvement

The pilot contains **90 frozen instance files**, 30 stochastic repetitions per stochastic algorithm and instance, and two objective-evaluation budgets (120 and 300). All 21,780 run records completed successfully and all returned assignments were feasible. The archive contains 4,542,750 optimizer objective evaluations in total.

The principal descriptive result is that GA has the best overall mean rank at both budgets and improves most strongly when the budget increases. BPSO is the next strongest stochastic method at the larger budget. Random Search is generally weakest on these small instances. Greedy is competitive at the lower budget, but it stops at a one-flip local optimum and does not improve when its cap is raised.

The inferential sample is much smaller than 90: the 90 files are nine communication/area variants of each of **10 underlying graph skeletons** (five graph families × two replicates). The statistical analysis therefore collapses profile variants and uses 10 paired graph-skeleton clusters. This is a pilot with limited independent graph diversity; it does not establish a universal ranking or justify claims about larger graphs or real hardware.

## 2. Experimental setup

### 2.1 Problem model

The benchmark uses Track A, an area-constrained additive-cost graph partitioning problem. Each task is assigned to software or hardware. The objective sums selected task costs and a communication penalty for every dependency whose endpoints are assigned to different platforms. The sum of hardware area for hardware-assigned tasks must remain within the area limit.

This objective is **not end-to-end execution time or makespan**. It does not model parallel scheduling, shared-resource contention, DMA, memory hierarchy, power, FPGA reconfiguration, or measured CPU/FPGA timing. The conclusions below apply only to this abstract benchmark model.

### 2.2 Instances and paired structure

The pilot selected every 12-task instance in core suite v1:

| Factor | Values |
|---|---|
| Graph families | chain, fork-join, layered, sparse-random, dense-random |
| Independent graph replicates per family | 2 |
| Communication profiles | compute-dominant, balanced, communication-dominant |
| Hardware-area profiles | loose, moderate, tight |
| Task count | 12 |
| Total frozen instance files | 5 × 2 × 3 × 3 = **90** |

For each family/replicate pair, the underlying task-graph skeleton and task costs are reused across the 3 × 3 communication/area profile variants. Those nine files are paired experimental conditions, not nine independent graph samples. Hence there are 5 × 2 = **10 independent graph-skeleton clusters** in this pilot.

### 2.3 Algorithms and parameters

| Algorithm | Parameters used |
|---|---|
| Random Search | Default uniform binary assignment sampling |
| Simulated Annealing | Initial temperature 10; cooling rate 0.995; minimum temperature 1e-8; one-bit neighbourhood |
| Genetic Algorithm | Population 40; crossover probability 0.9; mutation probability 1/12 (default 1/n); tournament size 3; elitism 1 |
| Binary PSO | Swarm 30; inertia 0.7; cognitive/social coefficients 1.5/1.5; velocity limit 4 |
| Greedy improvement | Deterministic one-bit-flip local improvement |

These are the recorded default configurations, not the result of a comprehensive hyperparameter-tuning study. The comparison therefore evaluates these specific implementations/configurations, not the best attainable performance of each algorithm family. No test instances were used for parameter tuning.

### 2.4 Run protocol

- Objective-evaluation budgets: **120 and 300**.
- Stochastic repetitions: **30 per instance, algorithm and budget**.
- Stochastic seeds were derived deterministically from the base seed, instance ID and run index; the same derived seed was paired across stochastic algorithms and budgets.
- Greedy is deterministic and was run once per instance and budget; repeated identical Greedy samples were not fabricated.
- Every optimizer call to the shared objective evaluator counts toward its budget. Greedy may stop before the cap when it reaches a one-flip local optimum.
- The experiment harness performs a separate canonical verification call after a successful optimizer run; this validation call is not included in the optimizer budget.
- Wall-clock runtime was recorded but not capped and is treated as secondary because it depends on the machine and system load.
- The merged archive contains 21,780 records: 21,600 stochastic runs plus 180 deterministic Greedy runs. There were zero failed runs.

Recorded environment: CPython 3.13.5, SciPy 1.17.0, Linux x86_64, five reported logical CPUs. Exact optima for all 90 12-task instances were generated by exhaustive enumeration and used to calculate optimality gaps.

## 3. Statistical methodology

### 3.1 Experimental unit and aggregation

For stochastic algorithms, the median objective over 30 successful repetitions is first calculated for each instance/algorithm/budget. Greedy contributes its single deterministic result. For an instance, each algorithm's objective is divided by the best objective among the five compared methods on that instance. The resulting relative ratios are averaged over the paired communication/area variants within each graph-skeleton cluster.

The inferential unit is therefore the **paired graph skeleton** (family, task count, replicate), not an individual stochastic run or a profile variant. The overall tests use 10 clusters. Communication-profile and area-profile tests use the same 10 clusters, each represented by its three paired variants for that factor level.

### 3.2 Tests and multiplicity

- Omnibus comparison: Friedman statistic on cluster-level mean relative ratios.
- Primary omnibus p-value: 50,000 within-cluster algorithm-label permutations, using a deterministic SHA-256-derived random seed and a Monte Carlo plus-one correction. The standard asymptotic chi-square p-value is retained as a sensitivity reference.
- Pairwise comparison: two-sided paired Wilcoxon signed-rank test on cluster-level relative ratios.
- Multiple comparisons: Holm correction across omnibus strata separately for each budget. The 10 overall pairwise comparisons at each budget are additionally corrected jointly across both budgets (20 overall comparisons total). A stricter sensitivity column corrects across all pairwise subgroup and overall tests.
- Effect size: matched-pairs rank-biserial correlation. For an A-minus-B contrast, positive values mean A tends to have worse relative ratios; negative values mean A tends to be better.
- Minimum inferential sample: five independent graph-skeleton clusters. Family-specific strata have only two clusters and are retained for descriptive ranking only.

Performance profiles, exact-gap distributions, stability summaries and feature correlations are descriptive. The 90 instance files are not treated as 90 independent graph samples in inferential tests.

## 4. Results

### 4.1 Overall ranking

Mean algorithm ranks from the overall Friedman analysis (rank 1 is best):

| Algorithm | 120 evaluations | 300 evaluations |
|---|---:|---:|
| Genetic Algorithm | **1.60** | **1.10** |
| Binary PSO | 2.80 | **1.90** |
| Greedy improvement | 2.30 | 3.40 |
| Simulated Annealing | 3.40 | 4.00 |
| Random Search | 4.90 | 4.60 |

At budget 120, Greedy's mean rank is between GA and BPSO. At budget 300, GA and BPSO improve their relative positions, while Greedy remains at its one-flip local optimum.

### 4.2 Omnibus algorithm differences

| Budget | Friedman statistic | Monte Carlo permutation p | Holm-adjusted permutation p | Kendall's W |
|---:|---:|---:|---:|---:|
| 120 | 25.04 | 0.000020 | 0.000140 | 0.626 |
| 300 | 34.51 | 0.000020 | 0.000140 | 0.863 |

For both budgets, the omnibus test rejects equality of algorithm performance at the 5% level after Holm correction across the seven tested strata (overall plus three communication and three area profiles). The asymptotic chi-square p-values are 4.94e-5 and 5.87e-7, respectively, and lead to the same conclusion.

The within-cluster permutation test assumes algorithm labels are exchangeable under the omnibus null. The permutation p-value of approximately 0.00002 is the Monte Carlo resolution floor in this run: none of the 50,000 permuted statistics was as extreme as the observed statistic. It should not be interpreted as a precisely estimated probability below that resolution. A significant omnibus test only establishes that at least one method differs; pairwise results are needed to identify supported contrasts.

### 4.3 Overall paired post-hoc comparisons

The following contrasts pass Holm correction across all 20 overall pairwise comparisons spanning both budgets. Each listed contrast had consistent direction across all 10 independent graph clusters (rank-biserial magnitude 1.0).

| Budget | Supported comparison | Adjusted p-value | Direction |
|---:|---|---:|---|
| 120 | Random Search vs SA | 0.0391 | SA better |
| 120 | Random Search vs GA | 0.0391 | GA better |
| 120 | Random Search vs BPSO | 0.0391 | BPSO better |
| 300 | Random Search vs GA | 0.0391 | GA better |
| 300 | Random Search vs BPSO | 0.0391 | BPSO better |
| 300 | SA vs GA | 0.0391 | GA better |
| 300 | SA vs BPSO | 0.0391 | BPSO better |
| 300 | GA vs Greedy | 0.0391 | GA better |
| 300 | BPSO vs Greedy | 0.0391 | BPSO better |

Two qualifications matter:

1. At budget 300, GA has a better mean rank than BPSO, but the GA–BPSO pair does **not** pass the correction across all 20 overall comparisons (adjusted p = 0.0781). This pilot does not establish that GA is statistically superior to BPSO.
2. Random Search vs Greedy at budget 120 has a within-budget adjusted p-value of approximately 0.041, but not after correction across both budgets (adjusted p = 0.0645). It is therefore not included among the supported primary contrasts.

The more conservative sensitivity correction across every overall and subgroup pairwise test is stricter still; none of the overall pairs passes that all-groups correction. The primary contrasts above use the pre-specified overall-comparison family, while subgroup pairwise comparisons remain exploratory.

### 4.4 Optimality gaps against exact references

The table reports the median and mean of the 90 instance-level median optimality gaps. Each instance-level gap is calculated from the median objective across stochastic repetitions (or the single Greedy result) relative to the proven exhaustive optimum.

| Algorithm | Median gap, 120 | Mean gap, 120 | Median gap, 300 | Mean gap, 300 |
|---|---:|---:|---:|---:|
| Random Search | 7.15% | 7.05% | 4.70% | 5.18% |
| Simulated Annealing | 3.15% | 4.51% | 3.07% | 4.37% |
| Genetic Algorithm | 1.89% | 3.24% | **0.00%** | **0.78%** |
| Binary PSO | 2.33% | 3.88% | **0.00%** | 1.38% |
| Greedy improvement | 1.10% | 4.03% | 1.10% | 4.03% |

At budget 300, the median instance-level gap is zero for GA and BPSO, meaning at least half of the instances have a median run objective equal to the exact optimum. Their mean gaps remain above zero because some instances are harder. Greedy's median gap does not change with budget because it reaches the same deterministic local optimum.

The mean across 90 files is descriptive because the files share only 10 base graph skeletons. Do not interpret these 90 values as 90 independent observations.

### 4.5 Budget effect

The median percentage improvement in cluster-averaged objective when increasing the budget from 120 to 300 was:

| Algorithm | Median improvement | Clusters improved | Holm-adjusted one-sided p |
|---|---:|---:|---:|
| Random Search | 1.760% | 10/10 | 0.0049 |
| Simulated Annealing | 0.078% | 9/10 | 0.0049 |
| Genetic Algorithm | 1.369% | 10/10 | 0.0049 |
| Binary PSO | 1.476% | 10/10 | 0.0049 |
| Greedy improvement | 0.000% | 0/10 | 1.0000 |

The directional budget effect is statistically consistent across the 10 clusters for the four stochastic algorithms. However, statistical significance should not obscure effect magnitude: the median improvement for SA is only about 0.08%. Greedy is unchanged, as expected when a deterministic local search terminates at a one-flip local optimum before exhausting the cap.

### 4.6 Run-to-run stability

Median cluster-averaged coefficient of variation (CV) of objective across the 30 stochastic runs:

| Algorithm | CV at 120 | CV at 300 |
|---|---:|---:|
| Random Search | 2.037% | 1.999% |
| Simulated Annealing | 1.813% | 1.759% |
| Genetic Algorithm | 1.696% | 0.905% |
| Binary PSO | 1.458% | **0.879%** |

Greedy is deterministic, so a run-to-run standard deviation is not defined. GA and BPSO show lower run-to-run variability at the larger budget in this pilot. These CV values are descriptive summaries, not inferential tests of stability.

### 4.7 Performance profiles

Fraction of the 90 frozen files where an algorithm's median objective is best or tied for best among the five compared methods (`tau = 1`):

| Algorithm | 120 evaluations | 300 evaluations |
|---|---:|---:|
| Random Search | 23.3% | 18.9% |
| Simulated Annealing | 45.6% | 32.2% |
| Genetic Algorithm | 57.8% | **98.9%** |
| Binary PSO | 48.9% | 76.7% |
| Greedy improvement | **61.1%** | 46.7% |

At 300 evaluations, GA's median objective is best or tied-best on 89 of the 90 instance files. At 120 evaluations, Greedy is best or tied-best on the largest fraction, although GA has the best average rank over independent graph clusters. This is a useful reminder that the performance profile and cluster-balanced Friedman ranking summarize different aspects of the paired design. Performance profiles are descriptive and depend on which algorithms are included.

### 4.8 Communication and area profiles

At budget 300, cluster-balanced mean ranks by communication profile are:

| Communication profile | Random | SA | GA | BPSO | Greedy |
|---|---:|---:|---:|---:|---:|
| Balanced | 4.60 | 3.55 | **1.20** | 2.05 | 3.60 |
| Communication-dominant | 3.05 | 3.65 | **2.00** | 2.65 | 3.65 |
| Compute-dominant | 4.50 | 4.30 | **1.40** | 1.60 | 3.20 |

GA has the best mean rank in each communication profile, but its relative advantage is smaller in communication-dominant cases. This is descriptive evidence from the specific synthetic scaling used in this suite, not a claim about real interconnects or hardware platforms.

For area profiles, GA and BPSO are also top-ranked at the 300-evaluation budget. Tight-area conditions produce a tie in mean rank (1.60 each). The graph-family-specific rankings are not suitable for inferential claims because each family has only two independent skeletons in this pilot.

## 5. Interpretation and research implications

The pilot supports several cautious observations:

1. Search budget matters. GA and BPSO improve substantially from 120 to 300 evaluations on this small benchmark; the deterministic Greedy baseline does not.
2. GA is the strongest method overall in this particular pilot, especially at 300 evaluations. The pairwise tests do not establish a statistically significant difference between GA and BPSO after correction across the overall comparisons.
3. Random Search is consistently weaker than GA/BPSO in the primary paired comparisons. It remains useful as a baseline, not as a competitive method here.
4. Greedy can be competitive at the smaller budget and often returns good solutions, but its local-optimum stopping behaviour limits benefit from a larger cap.
5. Communication profile appears to influence relative ranks, but the available sample is too small for graph-family-specific inference or broad generalization.

These observations are useful for guiding the next experiment design. They are not yet the main paper conclusion because the pilot only covers 12-task graphs and two independent graph replicates per family.

## 6. Limitations and threats to validity

- **Small independent sample:** 10 graph-skeleton clusters overall; two per graph family. Ninety files do not mean 90 independent graph structures.
- **One graph size:** only 12-task instances were analyzed. Scaling to 40 and 100 tasks remains untested.
- **Synthetic benchmarks:** no application-derived task graphs are included in this pilot.
- **Abstract objective:** the Track A sum objective is not an end-to-end makespan, energy metric or real platform performance measure.
- **Algorithm tuning:** default parameter configurations were used; no broad tuning or equalized tuning budget was evaluated. Conclusions apply to these configurations.
- **Small exact instances:** exhaustive references are available because 12 tasks require only 2^12 assignments. Larger instances need solver-proven references or a carefully labelled best-known baseline.
- **Runtime:** machine-dependent runtime was recorded but not used as the primary budget or inference metric.
- **Statistical power:** permutation p-values are Monte Carlo estimates with 50,000 draws; pairwise tests have only 10 independent paired clusters. The p-value resolution and limited cluster count should be stated in any paper.
- **Exploratory feature associations:** graph-feature correlations use 10 clusters and are not causal; they should not be used as evidence that a graph property causes an algorithm to perform better.

## 7. Next experiments

The next study should expand independent graph diversity, not merely create more communication/area variants of the same graph:

1. Run the 40- and 100-task benchmark sizes. Treat the larger-size study as a separate scaling experiment because exact optimum references may not be available for every case.
2. Increase independent generator replicates per family/size. More independent skeletons are needed for graph-family comparisons and stronger inference.
3. Scale evaluation budgets with problem size (for example, budgets proportional to task count) while keeping each instance's budget identical across algorithms. Fix this protocol before examining test results.
4. Obtain solver-proven optima for a selected subset of medium instances where feasible; retain MILP status and optimality gap when optimality is not proven.
5. Add application-derived task graphs as a separate track, without mixing their results with synthetic Track A instances.
6. Conduct hyperparameter tuning on a development set and freeze parameters before the final held-out comparison.

## 8. Reproduction

Install dependencies:

```bash
pip install -e ".[dev,analysis,ilp]"
```

Re-run the analysis from the preserved raw archive:

```bash
hwswbench-analyze \
  results/track_a/early_pilot/raw/run_results.jsonl \
  --output-dir results/track_a/early_pilot/analysis \
  --suite-root instances/core_v1
```

The main raw archive, convergence archive, merged CSVs, environment metadata and per-family batch metadata are preserved under `results/track_a/early_pilot/raw/`. The analysis outputs are under `results/track_a/early_pilot/analysis/`.

## 9. Result artifacts

- [Run-level raw JSONL](../results/track_a/early_pilot/raw/run_results.jsonl)
- [Convergence archive](../results/track_a/early_pilot/raw/convergence.jsonl)
- [Merged experiment metadata](../results/track_a/early_pilot/raw/experiment_metadata.json)
- [Per-family batch metadata manifest](../results/track_a/early_pilot/raw/batch_metadata_manifest.json)
- [Analysis report JSON](../results/track_a/early_pilot/analysis/analysis_report.json)
- [Statistical analysis notes](../results/track_a/early_pilot/analysis/ANALYSIS_NOTES.md)
- [Friedman tests](../results/track_a/early_pilot/analysis/friedman_tests.csv)
- [Pairwise Wilcoxon tests](../results/track_a/early_pilot/analysis/pairwise_wilcoxon_tests.csv)
- [Exact optimality gaps](../results/track_a/early_pilot/analysis/exact_optimality_gaps.csv)
- [Budget effects](../results/track_a/early_pilot/analysis/budget_effects.csv)
- [Performance profiles](../results/track_a/early_pilot/analysis/performance_profiles.csv)

### Figures

![Performance profiles](../results/track_a/early_pilot/analysis/performance_profiles.png)

![Exact optimality gaps](../results/track_a/early_pilot/analysis/exact_optimality_gaps.png)

![Convergence](../results/track_a/early_pilot/analysis/convergence_progress.png)

![Stability](../results/track_a/early_pilot/analysis/stability_by_budget.png)

![Average ranks by communication profile](../results/track_a/early_pilot/analysis/average_ranks_by_communication_profile.png)

![Average ranks by area profile](../results/track_a/early_pilot/analysis/average_ranks_by_area_profile.png)

![Average ranks by graph family](../results/track_a/early_pilot/analysis/average_ranks_by_graph_family.png)
