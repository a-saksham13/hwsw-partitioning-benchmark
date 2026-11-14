# Track A confirmatory wall-time analysis notes

## Executive summary

The three confirmatory batches completed with **356,400 successful records**: 118,800 each for 12-, 40-, and 100-task instances. All 180 selected instances per size were represented, all nine algorithms and all three wall-time budgets were present, and there were no missing or duplicate run combinations, failed runs, infeasible final assignments, hardware-area violations, or objective-component inconsistencies.

The inferential unit is the **independent graph skeleton**. Each size has 20 skeletons (five graph families × four held-out replicates), with nine paired communication/area variants per skeleton. Algorithms are ranked within each instance after summarizing repeated runs, then the nine profile variants are averaged within each skeleton. This avoids treating the 180 paired variants as 180 independent graphs.

The overall algorithm comparison is statistically significant at every task-size/budget combination. However, there is no single method that is statistically established as the unique winner across the full study. The leading method changes with task size and budget, and mean rank can differ from mean relative regret.

Two extreme wall-time records in the 12-task batch appear to reflect host/process suspension rather than search computation. They are retained and explicitly flagged; excluding them does not change any algorithm's mean rank at any task size or budget.

## 1. Frozen experiment design

- Task sizes: 12, 40, 100.
- Selected instances per task size: 180.
- Excluded calibration instances per task size: 45.
- Independent graph skeletons per size: 20 (five families × four held-out replicates).
- Paired profile variants per skeleton: nine (three communication profiles × three area profiles).
- Algorithms: Random Search, Simulated Annealing, Genetic Algorithm, Binary PSO, Greedy Improvement, Tabu Search, Diversified Tabu Search, FM-style Partitioning, Iterated Hill Climbing.
- Wall-time budgets: 0.05, 0.20, 0.80 seconds.
- Repetitions: 30 for each of seven stochastic algorithms; five timing repetitions for each of two deterministic algorithms.
- Expected records: 180 × 3 × (7 × 30 + 2 × 5) = 118,800 per size; 356,400 total.
- Primary clock: `time.perf_counter_ns()`.
- Secondary diagnostic: `time.process_time_ns()`.

All three metadata files report package version 0.8.1, schema version 3, base seed 20261030, and the same benchmark suite manifest SHA-256:

`c18448382f4c171ef498003e74b7969d0831d5e1bb96c6bb580ce99701506d97`

The selected design covers five graph families and replicates r01–r04. The excluded r00 cases are the calibration set. The n=12 batch carries the exact-reference file hash; n=40 and n=100 correctly have no exact references configured.

## 2. Data integrity and feasibility

Each batch has exactly 118,800 records and exactly the expected 180 × nine algorithms × three budgets × algorithm-specific repetition combinations. The checks found:

- Zero duplicate `(instance, algorithm, budget, run_index)` keys.
- Zero missing or unexpected combinations.
- Zero unsuccessful records.
- Zero infeasible final solutions or hardware-area constraint violations.
- Zero mismatches between the recorded objective and execution-cost + communication-cost sum.
- Zero inconsistencies in the recorded n=12 optimality-gap arithmetic.
- Zero paired-seed inconsistencies among stochastic algorithms.
- All records identify `perf_counter_ns` as their primary clock.

Full per-batch machine and metadata details are in `validation_summary.json` and the three `n12/n40/n100_validation.json` files.

## 3. Statistical method

For each instance, algorithm and budget, the median objective across its repetitions is used as the solution-quality summary. This is 30 stochastic observations for stochastic algorithms and five timing observations for deterministic algorithms. The five deterministic observations are **not** treated as five independent algorithm replications; they measure variation in the point at which a deterministic search is interrupted by the wall-time deadline.

For each instance, the nine algorithms are ranked by median objective (lower is better). The nine communication/area variants associated with the same graph skeleton are then averaged to obtain one rank per algorithm per skeleton. The resulting inferential sample is 20 independent skeletons for each size and budget.

Omnibus tests use a Friedman statistic on the 20 skeleton-level rank blocks and a within-skeleton algorithm-label permutation test with 50,000 draws. Kendall's W is reported as an effect-size measure. Pairwise comparisons use Wilcoxon signed-rank tests on the 20 paired skeleton-level mean ranks. Holm correction is applied globally across all 324 pairwise tests (36 pairs × nine size/budget settings). A separate Holm correction is applied across the nine omnibus permutation tests.

The reported mean relative gap is the percentage by which an algorithm's median objective exceeds the best observed algorithm objective on the same instance. It is **not** an optimality gap except in the 12-task analysis, where exact references are available.

## 4. Overall algorithm comparison

### 4.1 Descriptive leaders

| Task size | Wall budget | Best mean-rank method | Mean rank | Lowest mean relative gap | Mean relative gap |
|---:|---:|---|---:|---|---:|
| 12 | 50 ms | Tabu Search | 4.258 | Tabu Search | 0.001% |
| 12 | 200 ms | Random Search / Tabu Search (tie) | 4.297 | Random Search / Tabu Search (tie) | 0.000% |
| 12 | 800 ms | Random Search / Tabu Search (tie) | 4.311 | Random Search / Tabu Search (tie) | 0.000% |
| 40 | 50 ms | Diversified Tabu Search | 2.850 | FM-style | 0.407% |
| 40 | 200 ms | Diversified Tabu Search | 2.925 | Tabu Search | 0.363% |
| 40 | 800 ms | Diversified Tabu Search | 2.922 | Tabu Search | 0.289% |
| 100 | 50 ms | Simulated Annealing | 2.642 | Simulated Annealing | 0.847% |
| 100 | 200 ms | Genetic Algorithm | 3.092 | Genetic Algorithm | 1.780% |
| 100 | 800 ms | Diversified Tabu Search | 3.158 | FM-style | 0.645% |

These are descriptive leaders, not declarations of statistically unique winners. For every size/budget setting, the top mean-rank method versus the runner-up did **not** remain significant after global Holm correction across 324 pairwise comparisons. At n=100 and 50 ms, Simulated Annealing versus Genetic Algorithm had an unadjusted p-value of approximately 0.000574, but its global Holm-adjusted p-value was approximately 0.0723.

Mean rank and mean relative gap answer different questions. Mean rank rewards consistently placing ahead of alternatives, while relative gap reflects the magnitude of losses when a method is not best. For example, at n=100 and 800 ms, Diversified Tabu Search has the best mean rank (3.158), while FM-style Partitioning has the smallest mean relative gap (0.645%). At n=40, Diversified Tabu Search leads by mean rank at all budgets, while original Tabu Search or FM-style has smaller average regret. Both measures should be retained in the report.

### 4.2 Omnibus statistics

All nine cluster-aware omnibus tests are significant. Across the nine settings, Kendall's W ranges from 0.608 to 0.928. Each 50,000-draw cluster-permutation test had zero sampled statistics as extreme as the observed statistic, giving the Monte Carlo resolution `(0 + 1) / (50,000 + 1)`, approximately 0.000020. Holm-adjusted across the nine omnibus tests, this is approximately 0.00018.

| Size | Budget | Kendall's W | Cluster permutation p | Holm p (9 omnibus tests) |
|---:|---:|---:|---:|---:|
| 12 | 50 ms | 0.698 | 0.000020 | 0.00018 |
| 12 | 200 ms | 0.786 | 0.000020 | 0.00018 |
| 12 | 800 ms | 0.794 | 0.000020 | 0.00018 |
| 40 | 50 ms | 0.928 | 0.000020 | 0.00018 |
| 40 | 200 ms | 0.925 | 0.000020 | 0.00018 |
| 40 | 800 ms | 0.922 | 0.000020 | 0.00018 |
| 100 | 50 ms | 0.676 | 0.000020 | 0.00018 |
| 100 | 200 ms | 0.608 | 0.000020 | 0.00018 |
| 100 | 800 ms | 0.840 | 0.000020 | 0.00018 |

The number of globally Holm-significant pairwise rank comparisons (out of 36 per setting) is 14, 14, 14 for n=12; 29, 29, 28 for n=40; and 16, 15, 26 for n=100. These differences mostly distinguish stronger methods from clearly weaker methods; the leading pair is not consistently separable after the global correction.

## 5. Exact optimality results for 12-task instances

All 180 held-out 12-task instances have exact references. The table below reports the percentage of instances for which the **median solution across the algorithm's repetitions** reaches the proven optimum. It avoids treating deterministic timing repetitions as independent solution-quality observations.

| Algorithm | 50 ms | 200 ms | 800 ms |
|---|---:|---:|---:|
| Tabu Search | 99.44% | 100.00% | 100.00% |
| Random Search | 92.22% | 100.00% | 100.00% |
| Iterated Hill Climbing | 97.78% | 98.33% | 98.33% |
| Diversified Tabu Search | 96.67% | 97.78% | 97.78% |
| Binary PSO | 93.33% | 95.00% | 97.22% |
| Genetic Algorithm | 93.89% | 95.00% | 95.56% |
| FM-style Partitioning | 76.67% | 76.67% | 76.67% |
| Greedy Improvement | 56.11% | 56.11% | 56.11% |
| Simulated Annealing | 40.56% | 40.56% | 40.56% |

At 200 and 800 ms, Random Search and original Tabu Search reach the exact optimum on the median solution for all 180 instances. Random Search's run-level optimum hit rate is 100% at 800 ms; original Tabu Search's is approximately 99.94%. Several methods solve nearly all small instances rapidly, while Greedy, FM-style and Simulated Annealing plateau earlier under their current configurations.

No exact-optimality claim is made for n=40 or n=100.

## 6. Wall-time behavior and computational effort

The median measured wall time is close to the requested budget. The table below aggregates all algorithms and instances within each size/budget. The two extreme host-pause flags are excluded from robust timing percentiles, but remain in the raw results and are separately reported.

| Size | Budget | Median elapsed time | Median evaluations/run | Median evaluations per wall second | 95th percentile overshoot |
|---:|---:|---:|---:|---:|---:|
| 12 | 50 ms | 50.491 ms | 3,791 | 76,203 | 0.799 ms |
| 12 | 200 ms | 201.589 ms | 16,509 | 83,050 | 2.773 ms |
| 12 | 800 ms | 805.813 ms | 69,449 | 86,959 | 10.134 ms |
| 40 | 50 ms | 50.289 ms | 1,757 | 35,704 | 0.505 ms |
| 40 | 200 ms | 200.757 ms | 7,182 | 36,825 | 1.413 ms |
| 40 | 800 ms | 802.556 ms | 29,611 | 37,990 | 4.946 ms |
| 100 | 50 ms | 50.309 ms | 731 | 14,711 | 0.631 ms |
| 100 | 200 ms | 200.543 ms | 2,994 | 15,247 | 1.002 ms |
| 100 | 800 ms | 801.260 ms | 11,902 | 15,715 | 2.707 ms |

The same elapsed-time budget buys substantially fewer objective evaluations as task size grows. That is a useful demonstration of why evaluation-limited and time-limited benchmarking are distinct: 50 ms corresponds to a median of roughly 3,791 evaluations at n=12, 1,757 at n=40, and 731 at n=100.

The deadline is cooperative and checked at algorithm/evaluator boundaries, not enforced by an asynchronous hard interrupt. Rare long operations can overshoot. After excluding the two host-pause records, the largest observed overshoot is still 189.7 ms for n=12/50 ms, 100.1 ms for n=40/800 ms, and 347.0 ms for n=100/800 ms. The 95th and 99th percentiles are much smaller, but these maxima should be disclosed.

The secondary process CPU clock is coarse on this Windows 11 machine. The run records show zero process-CPU measurements for 7,158 of 356,400 records (2.01%), with non-zero readings commonly quantized in 15.625 ms steps. It should remain a diagnostic only; wall time is the primary measure.

## 7. Two extreme host-pause records

Two n=12 records have wall times many thousands of times larger than the requested budget, while reporting very little process CPU time:

| Algorithm | Budget | Wall time | Process CPU time | Overshoot |
|---|---:|---:|---:|---:|
| Tabu Search | 50 ms | 348.565 s | 0.03125 s | 348.515 s |
| Iterated Hill Climbing | 800 ms | 8,714.177 s | 0.34375 s | 8,713.377 s |

Both occur on `sparse_random__n012__comm-compute_dominant__area-loose__r02`. A transparent diagnostic flag marks records where wall time exceeds ten times the requested budget and process-CPU/wall-time ratio is below 1%. This flags exactly these two records. The pattern is consistent with a host/process suspension or prolonged external stall, not ordinary optimization work; the precise cause cannot be established from the logs alone.

The records are preserved in `flagged_host_pause_records.csv`. A sensitivity re-analysis excluding these two observations changes **none** of the mean-rank values or descriptive leaders, because the algorithm summaries use per-instance medians across repetitions. The raw observations have not been deleted or silently capped.

## 8. Deterministic timing repetitions

The two deterministic methods are Greedy Improvement and FM-style Partitioning. Five repetitions are used for timing and to reveal how a wall-time cutoff may stop a deterministic search at different points. Their final assignments are identical across repetitions for n=12. At n=40, only eight of 180 FM groups differ at the 50 ms budget; all other deterministic groups are identical. At n=100, the cutoff variation is much more visible:

- FM-style: 127/180 groups have multiple final assignments at 50 ms, 106/180 at 200 ms, and 25/180 at 800 ms.
- Greedy: 113/180 at 50 ms, 72/180 at 200 ms, and 10/180 at 800 ms.

This is not stochasticity in the algorithm's move selection. It reflects different points along the same deterministic search path being reached before the elapsed-time deadline on different timing repetitions. For solution-quality ranking, we therefore use each deterministic algorithm's median result within an instance/budget, rather than treating the five timing observations as independent runs.

## 9. Main interpretations

1. **Problem size changes algorithm ranking.** Tabu methods are strong on n=40, while Simulated Annealing and GA lead some n=100 budget settings. At 12 tasks, Tabu Search and Random Search reach proven optima on almost all instances with sufficient time.
2. **There is no universal winner.** The top method by average rank differs from the method with the lowest mean regret in some settings. Rankings should be read alongside magnitude-based gaps.
3. **Evaluation counts and elapsed time are not interchangeable.** Objective-evaluation throughput falls sharply as graph size increases.
4. **Time-limited deterministic algorithms can show output variability.** A deterministic search can terminate at different intermediate solutions when its wall-time boundary is reached at different points.
5. **The two extreme n=12 timing anomalies do not drive the ranking conclusions.** Sensitivity analysis produced exactly the same mean ranks with those two records excluded.

## 10. Limitations

- The benchmark instances are synthetic; findings should not be generalized to all real embedded applications.
- Only 20 independent graph skeletons per size are available for confirmatory inference, despite 180 paired profile instances.
- No exact references exist for 40- or 100-task instances, so their relative gaps are against the best observed method, not proven optima.
- The study uses one Windows 11 machine, Python 3.14.4, and serial execution. Wall-time results are environment-specific; CPU-time diagnostics are coarse on this platform.
- Cooperative deadline checks permit overshoot when an algorithm is inside a long operation. The large maximum overshoots are disclosed.
- Existing algorithm parameters are frozen configurations, not guaranteed best settings for each task size or budget. The benchmark compares these selected implementations/configurations, not the theoretical best attainable version of each algorithm.

## 11. Files in this analysis package

- `algorithm_rank_and_gap_summary.csv`
- `cluster_aware_friedman_tests.csv`
- `pairwise_cluster_rank_tests_holm.csv`
- `cluster_bootstrap_confidence_intervals.csv`
- `per_instance_algorithm_summary.csv`
- `per_instance_algorithm_summary_sensitivity_excluding_host_pauses.csv`
- `n12_exact_optimality_summary.csv`
- `n12_run_level_optimum_hit_rates.csv`
- `n12_time_to_target_summary.csv`
- `timing_and_throughput_summary.csv`
- `wall_time_budget_summary.csv`
- `deterministic_timing_repeat_variability.csv`
- `flagged_host_pause_records.csv`
- `host_pause_sensitivity_ranks.csv`
- `headline_results.json`
- `validation_summary.json` and per-batch validation JSON
- Mean-rank, mean-relative-gap, exact-hit-rate and evaluation-throughput plots

The original 356,400 run records, including convergence histories, remain in the included task-size result archives. This analysis package contains compact summaries and diagnostics rather than another copy of the multi-gigabyte uncompressed JSONL data.
