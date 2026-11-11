# Additional search algorithms

This document describes three methods added to the benchmark portfolio: Tabu Search, an area-constrained FM-style refinement method, and Iterated Hill Climbing. Together with the five baseline methods and the separately described diversified Tabu variant, these form the nine-algorithm evaluation-budget comparison.

All methods use the same `PartitioningProblem.evaluate()` function to score candidates and check feasibility. Each candidate evaluation consumes one unit of the configured evaluation budget, including an infeasible candidate. After an algorithm returns, the experiment runner independently verifies the final assignment; that verification call is recorded separately from the optimizer budget.

## Tabu Search (`tabu_search`)

Tabu Search starts with every task assigned to software, a guaranteed-feasible solution. It explores assignments by changing one task at a time.

- It evaluates the feasible one-task changes and selects the lowest-cost admissible move.
- A short tabu list temporarily prevents immediately reversing recent changes.
- A tabu move can still be accepted when it improves the best solution found so far (aspiration rule).
- If all feasible moves are tabu, the least-recently tabu feasible move can be selected to avoid a dead end.
- If the budget ends part-way through a neighbourhood scan, the incomplete scan is not treated as a local optimum. The best feasible candidate already evaluated is returned.

Default parameters are `tabu_tenure=7` and `tenure_jitter=2`. The implementation is a standalone feasibility-preserving Tabu Search baseline. It is not a reproduction of the Tabu Search-based memetic algorithm of Lin, Zhu and Ali, which also uses population updates and path relinking [1].

## Area-constrained FM-style refinement (`fm_partitioning`)

This deterministic method uses a sequence of single-task moves inspired by Fiduccia–Mattheyses partition refinement.

- It starts with all tasks in software.
- During a pass, each task is considered at most once. The best feasible move among the currently unlocked tasks is selected, and that task is locked for the rest of the pass.
- A move may temporarily increase the objective. This allows a pass to cross an unfavourable intermediate assignment.
- At the end of a pass, the best prefix is retained as the starting point for the next pass.
- Every accepted assignment respects the hardware-area limit; infeasible intermediate assignments are never accepted.
- An incomplete pass caused by the evaluation cap cannot establish a local optimum. The best feasible assignment observed is returned.

The method has no tunable search parameters and is run once per instance and budget. Its name is qualified as **FM-style** because the benchmark has a knapsack-like area constraint rather than the balanced-bisection constraint of classical graph partitioning. This is a feasibility-preserving single-vertex adaptation, not a claim to reproduce one particular published KL/FM algorithm. See Mann, Orbán and Farkas [2] for prior work adapting KL/FM ideas to HW/SW partitioning.

## Iterated Hill Climbing (`iterated_hill_climbing`)

Iterated Hill Climbing combines local descent with repeated perturbations.

- It begins with an all-software feasible assignment.
- A descent step evaluates the one-task neighbourhood and accepts the best strictly improving feasible move.
- Descent ends at a one-task local optimum or when the evaluation budget cannot complete the next neighbourhood scan.
- A seeded perturbation changes a subset of bits in the best incumbent. A repair step restores feasibility if the hardware-area limit would be exceeded.
- Descent is then repeated from the perturbed assignment, while retaining the best solution found across all iterations.

The default perturbation size is `min(n_tasks, max(2, ceil(sqrt(n_tasks))))`. This is a perturb-and-descent baseline related to restart hill climbing; it is not a line-by-line reproduction of a particular published method.

## Position in the nine-method comparison

| Method | Search type | Repetition treatment |
|---|---|---:|
| Random Search | Independent random assignments | 30 runs |
| Simulated Annealing | Temperature-guided one-task moves | 30 runs |
| Genetic Algorithm | Population search with crossover and mutation | 30 runs |
| Binary PSO | Binary particle-swarm search | 30 runs |
| Greedy Improvement | Deterministic one-task improvement | 1 run |
| Tabu Search | One-task local search with tabu memory | 30 runs |
| FM-style refinement | Locked single-task pass with best-prefix retention | 1 run |
| Iterated Hill Climbing | Perturbation followed by local descent | 30 runs |
| Diversified Tabu Search | Tabu search with sampled exchange moves | 30 runs |

The common evaluation-budget study uses the same frozen instances, objective evaluator, size-specific budgets, seed policy, and analysis procedure for the methods. Results and inference are reported in the [consolidated research report](../reports/evaluation-budget-study-report.md) and in the derived [analysis tables](../analysis/README.md).

## Implementation and tests

The implementations are in:

- `src/hwswbench/advanced_algorithms.py`
- `src/hwswbench/algorithms.py`
- `src/hwswbench/experiment.py`

The unit tests are in `tests/test_advanced_algorithms.py`, `tests/test_algorithms.py`, and `tests/test_experiment.py`.

## References

[1] H. Lin, X. Zhu, and M. Ali, “A tabu search-based memetic algorithm for hardware/software partitioning,” *Mathematical Problems in Engineering*, 2014, Article 103059. DOI: [10.1155/2014/103059](https://doi.org/10.1155/2014/103059).

[2] A. Mann, R. Orbán, and T. Farkas, “Evaluating the Kernighan-Lin Heuristic for Hardware/Software Partitioning,” *International Journal of Applied Mathematics and Computer Science*, 17(2), 249–267, 2007. DOI: [10.2478/v10006-007-0022-3](https://doi.org/10.2478/v10006-007-0022-3).
