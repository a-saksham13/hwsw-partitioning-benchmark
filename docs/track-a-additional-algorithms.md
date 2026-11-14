# Additional algorithms for Track A

**Release:** v0.7.0  
**Problem track:** Track A, area-constrained additive-cost HW/SW partitioning  
**Status:** Implemented and unit-tested. Full benchmark experiments are not included in this release.

## 1. Objective

the algorithm expansion study expands the Track A portfolio with three algorithms selected because they represent distinct search ideas with relevant precedent in HW/SW partitioning literature:

1. Tabu Search (TS), a memory-based local metaheuristic;
2. an area-constrained Fiduccia–Mattheyses-style (FM-style) pass heuristic;
3. Iterated Hill Climbing (IHC), a perturb-and-descent local-search method.

The original v0.6.0 benchmark suite, objective, feasibility rule, exact references, and five original algorithms are unchanged. New results should be stored in separate the algorithm expansion study output directories. The baseline evaluation-budget archives remain valid and do not need to be rerun.

## 2. Shared comparison contract

All three methods use `PartitioningProblem.evaluate()` as the canonical objective and feasibility oracle. Every call made while scoring a candidate consumes one unit of `max_evaluations`, including infeasible candidates. The harness independently re-evaluates the final assignment after the optimizer returns; that validation call is not charged to the optimizer's budget.

The common Track A problem remains:

$$
\min_x \sum_i ((1-x_i)t_i^{SW}+x_i t_i^{HW})
+\sum_{(i,j)\in E}c_{ij}|x_i-x_j|
$$

subject to:

$$
\sum_i a_i x_i\leq A_{max}, \qquad x_i\in\{0,1\}.
$$

No scheduling or makespan semantics are introduced in the algorithm expansion study.

## 3. Algorithm definitions and implementation boundaries

### 3.1 Tabu Search (`tabu_search`)

- **Initial state:** all tasks in software, which is always area-feasible.
- **Neighbourhood:** flip one task's HW/SW assignment bit.
- **Move selection:** evaluate the complete one-flip neighbourhood and select the lowest-objective feasible move that is not tabu.
- **Tabu memory:** the selected task's reverse flip is forbidden for a short tenure. The tenure is sampled from a seeded range around the configured base tenure.
- **Aspiration:** a tabu move may be selected if it improves the global incumbent.
- **Fallback:** if all feasible neighbours are tabu, the least-recently tabu feasible move is allowed to prevent deadlock.
- **Budget truncation:** if the evaluation budget ends part-way through a neighbourhood, no move is selected from that incomplete scan. The best feasible candidate already evaluated is returned.

Default parameters: `tabu_tenure=7`, `tenure_jitter=2`.

This is a standalone, feasibility-preserving Tabu Search baseline. It is **not** a reproduction of Lin, Zhu and Ali's 2014 tabu-search-based memetic algorithm, which additionally uses adaptive penalty handling, path relinking, and population updating [1].

### 3.2 Area-constrained FM-style partition refinement (`fm_partitioning`)

- **Initial state:** all tasks in software.
- **Pass:** consider one-bit flips for every currently unlocked task; choose the feasible move with the lowest resulting objective and lock that task for the remainder of the pass.
- **Non-improving moves:** allowed within a pass, so a sequence can cross a temporarily worse intermediate assignment.
- **Best prefix:** retain the best objective reached at any prefix of a completed pass. The next pass starts from that best prefix.
- **Feasibility:** every accepted move must satisfy the hardware-area constraint; no infeasible intermediate partition is accepted.
- **Budget truncation:** a partially scanned pass cannot establish a local optimum. The method returns the best feasible assignment observed by the canonical evaluator.

No algorithm parameters are required. This method is deterministic and the runner executes it once per instance and budget, rather than manufacturing repeated identical runs.

**Important naming qualification:** classic Kernighan–Lin is generally described in terms of pair exchanges for balanced graph bisection; classic FM uses a gain-based sequence of single-vertex moves and best-prefix rollback. Track A has a binary partition with a knapsack-style hardware-area constraint rather than an equal-size bisection constraint. The implementation therefore uses a feasibility-preserving, single-vertex FM-style adaptation. It does not claim to reproduce a particular published KL/FM variant. Mann, Orbán and Farkas specifically evaluated adaptations of KL/FM to HW/SW partitioning [2].

### 3.3 Iterated Hill Climbing (`iterated_hill_climbing`)

- **Initial state:** all tasks in software.
- **Descent:** evaluate the full one-flip neighbourhood and take the best strictly improving feasible move; repeat until a one-flip local optimum is reached.
- **Perturbation:** flip a seeded subset of bits in the best incumbent and repair the result if it exceeds the hardware-area limit.
- **Iteration:** run another best-improvement descent from the perturbed feasible assignment.
- **Default perturbation size:** `min(n_tasks, max(2, ceil(sqrt(n_tasks))))`.
- **Budget truncation:** an incomplete neighbourhood scan is not declared a local optimum. The global best feasible assignment evaluated so far is returned.

This is a perturb-and-descent IHC baseline. It is related in spirit to restart hill climbing, but is not a line-by-line reproduction of the restart-hill-climbing method in Díaz Pando et al. [3]. That paper compared several methods under a different multi-objective/fuzzy HW/SW formulation and reported restart hill climbing as strong on its tested cases. Its ranking should not be assumed to transfer to Track A.

## 4. Runner integration

The current Track A portfolio contains nine registered methods. The diversified Tabu Search variant is described in [the Tabu Search diversification note](track-a-tabu-search-diversification.md):

- Random Search
- Simulated Annealing
- Genetic Algorithm
- Binary Particle Swarm Optimization
- Greedy Improvement
- Original one-flip Tabu Search
- Diversified Tabu Search (the Tabu Search diversification study)
- FM-style partition refinement
- Iterated Hill Climbing

`fm_partitioning` is registered as deterministic. `tabu_search`, `tabu_search_diversified`, and `iterated_hill_climbing` are stochastic and receive the standard stable, paired seed derived from base seed, instance ID, and run index. The analysis algorithm ordering and stability plots have been updated accordingly.

New default parameters are recorded in `experiment_metadata.json` and every run record:

```json
{
  "tabu_search": {
    "tabu_tenure": 7,
    "tenure_jitter": 2
  },
  "tabu_search_diversified": {
    "tabu_tenure": 7,
    "tenure_jitter": 2,
    "swap_candidates": 12,
    "move_tolerance_fraction": 0.0005
  },
  "fm_partitioning": {},
  "iterated_hill_climbing": {
    "perturbation_size": null
  }
}
```

`null` means that IHC calculates its default perturbation size from the number of tasks.

## 5. Reusing baseline evaluation-budget study results without rerunning the original algorithms

The baseline evaluation-budget study archives already contain the five original methods on the expanded 675-instance suite, with:

- suite-manifest SHA-256: `c18448382f4c171ef498003e74b7969d0831d5e1bb96c6bb580ce99701506d97`;
- base seed: `20261030`;
- 30 stochastic repetitions;
- the same size-specific evaluation budgets used below.

Therefore, run **only the three new methods** for the algorithm expansion study. Use the same frozen suite, base seed, budgets, selected instances and 30 repetitions. This lets the new records be paired with the already-completed baseline records. Do not rerun Random Search, SA, GA, BPSO or Greedy merely to add the algorithm expansion study.

### Smoke tests

Run these before the full additions. Each selects the five `chain` replicates at one communication/area setting. Each smoke produces 70 run records. The 12-task smoke uses exact references; the larger sizes do not. The commands below use PowerShell line continuations (backticks); replace them with trailing backslashes when using Bash.

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_algorithm_smoke_n12 `
  --algorithms tabu_search fm_partitioning iterated_hill_climbing `
  --budgets 120 300 --runs 3 --base-seed 20261030 `
  --graph-families chain --task-sizes 12 `
  --communication-profiles balanced --area-profiles moderate `
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_algorithm_smoke_n40 `
  --algorithms tabu_search fm_partitioning iterated_hill_climbing `
  --budgets 400 1000 --runs 3 --base-seed 20261030 `
  --graph-families chain --task-sizes 40 `
  --communication-profiles balanced --area-profiles moderate `
  --no-exact-references
```

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_algorithm_smoke_n100 `
  --algorithms tabu_search fm_partitioning iterated_hill_climbing `
  --budgets 1000 2500 --runs 3 --base-seed 20261030 `
  --graph-families chain --task-sizes 100 `
  --communication-profiles balanced --area-profiles moderate `
  --no-exact-references
```

Each smoke output should complete without failed runs, report feasible final assignments, and have the expected deterministic/stochastic record counts. Do not merge smoke records with the full baseline evaluation-budget study results.

### Full the algorithm expansion study additions

After the smoke runs pass, execute the following three additions-only batches. Each adds 27,450 records (27,000 stochastic records from TS/IHC and 450 deterministic FM records). The three batches add 82,350 records in total. They do not rerun the 163,350 baseline records.

**12 tasks:**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_additions_n12 `
  --algorithms tabu_search fm_partitioning iterated_hill_climbing `
  --budgets 120 300 --runs 30 --base-seed 20261030 `
  --task-sizes 12 `
  --reference-file references/exact_optima_expanded_v2_5rep.json
```

**40 tasks:**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_additions_n40 `
  --algorithms tabu_search fm_partitioning iterated_hill_climbing `
  --budgets 400 1000 --runs 30 --base-seed 20261030 `
  --task-sizes 40 --no-exact-references
```

**100 tasks:**

```powershell
hwswbench-run-experiments `
  --suite-root instances/expanded_v2_5rep `
  --output-dir /tmp/track_a_additions_n100 `
  --algorithms tabu_search fm_partitioning iterated_hill_climbing `
  --budgets 1000 2500 --runs 30 --base-seed 20261030 `
  --task-sizes 100 --no-exact-references
```

## 6. Merge and analyze with baseline evaluation-budget study

Use the new `hwswbench-merge-results` command **separately for each task size**. Supply the baseline evaluation-budget study `run_results.jsonl` and matching the algorithm expansion study additions `run_results.jsonl`. The command verifies the common suite-manifest hash, selected instance IDs, budgets, base seed, repetition count, reference hash and schema version. It rejects duplicate run identities and mismatched benchmark instances.

Example for 12 tasks (assuming the uploaded baseline evaluation-budget study ZIP has been extracted to `/tmp/track_a_baseline/`, with `n12`, `n40` and `n100` subfolders):

```powershell
hwswbench-merge-results `
  /tmp/track_a_baseline/n12/run_results.jsonl `
  /tmp/track_a_additions_n12/run_results.jsonl `
  --output /tmp/track_a_combined_n12/run_results.jsonl
```

Then run the cluster-aware analysis:

```powershell
hwswbench-analyze `
  /tmp/track_a_combined_n12/run_results.jsonl `
  --output-dir /tmp/track_a_addition_analysis_n12 `
  --suite-root instances/expanded_v2_5rep
```

Repeat for 40 and 100 tasks. The inferential unit remains the independent graph skeleton: five replicates per family/size, with nine communication/area conditions paired within each skeleton. Do not treat 225 files per size as 225 independent graphs.

## 7. Validation performed for v0.7.0

- Unit tests: **71 passed**.
- Short direct smoke calls on 12-, 40- and 100-task synthetic instances exercised all three new methods at representative baseline evaluation-budget study budgets. All returned feasible assignments and stayed within their evaluation caps.
- End-to-end runner plus cluster-aware analysis smoke at initial the algorithm expansion study release: 45 chain instances (five graph replicates crossed with all nine communication/area conditions), the eight the algorithm expansion study algorithms, three stochastic repetitions and one budget. It produced 900 successful records, zero failures, five complete graph-skeleton clusters in each analyzed group, and seven cluster-aware omnibus test groups. This is an integration check, not a result to generalize beyond the smoke subset.
- The full the algorithm expansion study additions-only batches were run after the initial v0.7.0 packaging. Their results are a historical input to the the Tabu Search diversification study protocol; they are not bundled in this source archive.

## 8. Interpretation and limitations

The new defaults are initial benchmark settings, not universally tuned parameter values. Tune only on separate development instances, record all tested configurations, and freeze settings before the full comparison. In particular:

- TS is a basic one-flip tabu method, not the full memetic TSMA in [1].
- The FM method is a single-vertex, area-feasible adaptation and should not be cited as an exact reimplementation of classic KL or FM.
- IHC uses a specified perturb-and-descent rule; it is related to, but not identical with, every restart hill-climbing variant.
- All three optimize Track A's additive objective. No Track B scheduling conclusions follow from this study stage.
- Objective-evaluation budgets do not count all algorithm-internal work. process CPU-time study will add an explicitly separate time-limited compute-budget experiment mode.

## 9. References

[1] G. Lin, W. Zhu, and M. M. Ali, “A Tabu Search-Based Memetic Algorithm for Hardware/Software Partitioning,” *Mathematical Problems in Engineering*, 2014, Article 103059. https://doi.org/10.1155/2014/103059

[2] Z. Mann, A. Orbán, and V. Farkas, “Evaluating the Kernighan-Lin Heuristic for Hardware/Software Partitioning,” *International Journal of Applied Mathematics and Computer Science*, vol. 17, no. 2, pp. 249–267, 2007. https://doi.org/10.2478/v10006-007-0022-3

[3] H. Díaz Pando, S. Cuenca Asensi, R. Sepúlveda Lima, J. Fajardo Calderín, and A. Rosete Suárez, “An Application of Fuzzy Logic for Hardware/Software Partitioning in Embedded Systems,” *Computación y Sistemas*, vol. 17, no. 1, pp. 25–39, 2013. https://www.scielo.org.mx/scielo.php?pid=S1405-55462013000100004&script=sci_arttext

[4] X. Tian, D. Ouyang, H. Zhou, L. Jiang, and L. Zhang, “HSLS: An Efficient Local Search Algorithm for the Hardware and Software Partitioning Problem,” *Electronics Letters*, vol. 58, no. 21, pp. 789–791, 2022. https://doi.org/10.1049/ell2.12603
