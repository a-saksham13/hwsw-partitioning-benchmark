# Initial algorithm portfolio

This document describes the algorithm implementations added in v0.3.0.

## Common evaluation contract

All optimizers call `PartitioningProblem.evaluate()` and use its returned
objective and feasibility flag. The canonical objective and constraint are
specified in `problem-formulation.md`.

For the stochastic algorithms, `max_evaluations` counts every call to the
canonical evaluator, including evaluations of infeasible candidates and
initial points. The returned `Solution.evaluations` is therefore directly
comparable across these methods. `feasible_evaluations` records how many of
those calls returned feasible assignments. Wall-clock runtime is recorded but
is hardware-, interpreter- and load-dependent; objective-evaluation count is
the primary controlled budget.

The greedy method accepts the same optional evaluation cap. Without a cap, it
runs until it has scanned a complete neighbourhood without finding an
improving feasible one-flip move. With a cap, it may stop part-way through a
neighbourhood and must be treated as a budget-limited run, not necessarily a
local optimum. Exact enumeration has a structurally determined budget of
`2**n_tasks` and is intended as an optimum reference only for small instances.
The optional MILP solver uses `scipy.optimize.milp` (HiGHS) and reports
`optimality_proven=True` only when the solver returns optimal status with a
requested relative MIP gap of exactly zero. Its `Solution.evaluations == 1`
counts only the final independent call to the canonical evaluator; internal MIP
branching, cuts and node evaluations are solver-specific and are not comparable
to metaheuristic objective-evaluation counts. Compare MILP using solver runtime,
status and MIP gap instead.

## Implemented methods

| Method | Search strategy | Feasibility handling | Seed |
|---|---|---|---|
| Random Search | Independent Bernoulli(0.5) bitstrings | Infeasible bitstrings are evaluated and rejected; all-software is the initial incumbent | Yes |
| Simulated Annealing | Random one-bit flip; geometric cooling | Infeasible neighbours are evaluated and rejected | Yes |
| Genetic Algorithm | Tournament selection, uniform crossover, bit-flip mutation, elitism | Randomized repair moves selected HW tasks to SW until area-feasible | Yes |
| Binary PSO | Sigmoid-velocity binary particle swarm | Randomized repair after position update | Yes |
| Greedy Improvement | Best feasible one-bit SW-to-HW improvement | Candidate area checked before objective evaluation | No |
| Exact Enumeration | Exhaustive enumeration of all binary assignments | Infeasible assignments are evaluated and excluded from incumbent | No |
| MILP (HiGHS) | Binary linear formulation solved by SciPy/HiGHS | Area and edge-cut constraints are encoded in the MILP | No |

### Initialization and repair notes

GA and BPSO begin with an all-software individual/particle and use randomized
sequential packing to create additional feasible starts. This initializer is
not uniform over the feasible set. Their offspring/updated positions are
repaired by randomly moving selected HW tasks to software until the area limit
is met. The repair calculations are not calls to the objective evaluator and
therefore do not consume objective-evaluation budget, but their runtime is
included in measured wall-clock time.

Random Search samples independent binary assignments without repair. This is
a deliberately simple baseline; under tight area limits it may spend a large
fraction of its budget on infeasible candidates. This behaviour is visible in
`feasible_evaluations / evaluations` and should not be hidden.

SA's initial temperature is measured in the units of the objective. Its
default value is a starting configuration, not a claim of universally good
tuning. GA/BPSO/SA hyperparameters must be tuned using development instances
and frozen before held-out test experiments.

## API example

```python
from hwswbench import (
    binary_particle_swarm_optimization,
    genetic_algorithm,
    greedy_improvement,
    milp_partitioning,
    random_search,
    simulated_annealing,
)
from hwswbench.io import load_problem_json

problem, metadata = load_problem_json("instances/core_v1/instances/example.json")
budget = 2_000

results = [
    milp_partitioning(problem),  # install the optional SciPy dependency
    random_search(problem, max_evaluations=budget, seed=2026),
    simulated_annealing(problem, max_evaluations=budget, seed=2026),
    genetic_algorithm(problem, max_evaluations=budget, seed=2026),
    binary_particle_swarm_optimization(problem, max_evaluations=budget, seed=2026),
    greedy_improvement(problem, max_evaluations=budget),
]

for result in results:
    print(
        result.algorithm,
        result.evaluation.objective,
        result.evaluations,
        result.feasible_evaluations,
        result.runtime_seconds,
    )
```

Use distinct seeds for independent stochastic runs. Using the same seed across
different algorithms is reproducible but does not make their random streams or
search trajectories equivalent.

## Known limitations

- The Track A objective is additive task cost plus symmetric boundary penalties;
  it is not an end-to-end DAG schedule makespan.
- The GA/BPSO repair operator can introduce a search bias. This is part of the
  current algorithm definition and must be reported.
- Random Search's infeasible sample rate can be high with tight resource limits.
- SA defaults should be tuned on a development set; no tuning result is claimed
  by this release.
- MILP requires the optional `ilp` dependency (`pip install -e '.[ilp]'`). Its
  reported evaluation count is not comparable to metaheuristic oracle counts.
- These implementations are baselines for experimental study, not assertions
  that one method is universally superior.
