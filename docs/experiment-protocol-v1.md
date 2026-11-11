# Experiment protocol v1

This document specifies the first reproducible experimental protocol for Track A.
It is intended to make comparisons auditable, not to imply that the synthetic
suite fully represents deployed embedded systems.

## 1. Algorithms in the primary comparison

The default runner compares:

- Random Search
- Simulated Annealing
- Genetic Algorithm
- Binary Particle Swarm Optimization
- Greedy best-improvement

The same `PartitioningProblem.evaluate()` implementation defines the objective
and feasibility for every method. Exact enumeration references are loaded from
the separately frozen reference file where available. The optional SciPy/HiGHS
MILP solver is not part of the primary equal-evaluation-budget comparison because
its internal branch-and-bound work is not measured in calls to the Python
objective evaluator. MILP should be reported separately with its solver status,
wall-clock time and MIP gap.

## 2. Primary computational budget

The primary budget is the maximum number of calls to the canonical objective
and feasibility evaluator (`max_evaluations`). Use the same budget values for
all algorithms on a given instance.

- Random Search, Simulated Annealing, GA and Binary PSO consume the full budget.
- Greedy best-improvement is deterministic and runs once per instance and
  budget. It may terminate before the cap when it reaches a one-flip local
  optimum. Its actual evaluation count and budget utilization are recorded.
- Runtime is recorded but is not capped by the runner. It is machine-dependent
  and should be treated as a secondary measure unless all runs use a controlled
  machine and execution environment.

An evaluation budget is the number of calls to `PartitioningProblem.evaluate()`
made by the optimizer during search. After a run returns, the harness performs
one independent canonical re-evaluation of the reported assignment to verify
its objective decomposition and feasibility. This post-run validation call is
recorded separately as `canonical_validation_calls` and is not charged to the
search budget or optimizer runtime. Algorithm-internal operations that do not
call the evaluator are not counted. In particular, MILP solver operations are
not commensurate with the objective-evaluation count.

## 3. Repetitions, seeds and execution order

Stochastic algorithms are run `n_runs` times. A run seed is derived from the
base seed, instance ID and run index using SHA-256; Python's process-randomized
`hash()` is never used. The same derived seed is supplied to each stochastic
algorithm for a given instance and run index (paired seed policy). Algorithms
are deterministically shuffled within each instance/budget/run block to reduce
systematic execution-order effects. The order index is stored in each record.

Greedy is run once because repeating a deterministic method would create
identical pseudo-replicates and misleadingly suggest a measured distribution.

## 4. Hyperparameters and leakage control

Default parameters are written into `experiment_metadata.json` and into each
run record. Overrides may be supplied using a JSON file. Do not tune on the
instances used for final reporting. Choose parameters using separate
preliminary/development instances, freeze the configuration, and then run the
reported experiment. Report all tested parameter configurations and avoid
selecting only the best random seed.

## 5. Frozen inputs and integrity checks

Before running, the runner verifies SHA-256 for every instance in the suite
manifest. If an exact reference is provided, it checks suite/model compatibility
and verifies that the reference hash matches the frozen instance. A run that
appears to beat a proven optimum beyond numerical tolerance is treated as an
experiment error and recorded as failed.

The frozen instance JSON files and manifest are the source of truth, not the
seed alone. Any change to task costs, topology, area capacity, generator rules or
the objective model requires a new benchmark-suite/model version.

## 6. Recorded outputs

Each experiment directory contains:

- `experiment_metadata.json`: configuration, suite-manifest hash, environment,
  software versions, selected instances and completion status.
- `run_results.jsonl`: one raw record per algorithm/instance/budget/run,
  including assignment, objective decomposition, parameters and sampled
  best-so-far convergence checkpoints.
- `run_results.csv`: flattened scalar run-level results.
- `convergence.jsonl`: long-form best-so-far checkpoints for plotting.
- `summary_by_instance.csv`: statistics across runs for each instance,
  algorithm and budget.
- `summary_by_category.csv`: statistics grouped by algorithm, budget, graph
  family, task count, communication profile and area profile. Category summaries
pool runs across instance replicates, so their standard deviations combine
within-instance run variation and between-instance variation. Use
`summary_by_instance.csv` to inspect stochastic run variation on a fixed instance.

Failures are retained as records with an error type and message; they are not
silently dropped. Summary tables report failed and successful run counts.

## 7. Summary statistics

The runner reports mean, median, sample standard deviation, minimum and maximum
objective; mean/median runtime; mean/median evaluations used; run success rate;
and candidate-feasibility rate (feasible evaluated candidates divided by all
evaluated candidates). Candidate-feasibility rate is useful because the current
methods handle infeasible candidates differently: Random Search and Simulated
Annealing evaluate infeasible proposals, while GA and Binary PSO repair them
before evaluation; Greedy skips area-infeasible additions. Returned incumbents
are independently checked and must be feasible. Where a proven exact reference
exists, percentage optimality gap and reference-reach rate are also reported.

For objective value `f` and proven optimum `f*`, the percentage gap is

`100 * max(0, f - f*) / max(abs(f*), 1e-12)`.

The exact-reference reach test uses a relative/absolute numerical tolerance of
`1e-7 * max(1, abs(f*))`.

Sample standard deviation is left undefined when a group has fewer than two
observations (for example, the one-run deterministic Greedy baseline at the
instance level). These descriptive summaries are not significance tests. Paired statistical
comparisons, multiple-comparison correction and performance profiles belong to
the separate statistical analysis process.

## 8. Limitations and interpretation

The current Track A objective is an area-constrained additive task-cost plus
boundary-communication model. It is not an end-to-end schedule/makespan model.
The synthetic graph/cost distributions are controlled experimental constructs,
not empirically calibrated application workloads. Results should be interpreted
as behaviour on this model and suite, not as universal rankings for real
CPU/FPGA systems.

Runtime comparisons across different machines are not directly comparable.
The runner records machine metadata to support interpretation, but does not
pin CPU frequency, isolate cores, or enforce wall-clock deadlines.
