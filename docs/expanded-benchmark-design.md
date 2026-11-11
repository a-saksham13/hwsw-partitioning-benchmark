# Expanded five-replicate benchmark design

## Purpose

The expanded suite increases the number of independent graph skeletons from
2 to 5 replicates per graph-family/task-size combination. It retains the
factorial communication and area profiles so comparisons remain paired.

This is an expanded synthetic benchmark, not evidence that the generator
represents deployed embedded applications.

## Frozen suite

- Suite directory: `instances/expanded_v2_5rep/`
- Master seed: `20261030`
- Graph families: chain, fork-join, layered, sparse-random, dense-random
- Task sizes: 12, 40, 100
- Communication profiles: compute-dominant, balanced, communication-dominant
- Area profiles: tight, moderate, loose
- Independent graph replicates: 5
- Total instances: 5 × 3 × 3 × 3 × 5 = **675**
- Exact exhaustive references: all 225 instances with 12 tasks
- Integrity: all 675 instance hashes verified against the manifest

The underlying graph skeleton is identified by graph family, task size, and
replicate. Communication and area variants sharing that key are paired
conditions, not independent graph samples. The expanded suite therefore has
75 underlying graph skeletons, with five replicates in each family/size cell.

## Experimental design

Run the three task sizes as separate batches because their evaluation budgets
are intentionally different. Keep the same algorithms, repetition count,
and base seed across the three batches.

| Tasks | Budgets | Stochastic repetitions | Exact references |
|---:|---:|---:|---|
| 12 | 120, 300 | 30 | Yes, exhaustive |
| 40 | 400, 1,000 | 30 | No by default |
| 100 | 1,000, 2,500 | 30 | No by default |

Primary algorithms: Random Search, Simulated Annealing, Genetic Algorithm,
Binary PSO, and Greedy improvement. The first four are stochastic; Greedy is
deterministic and is run once per instance/budget.

The complete experiment is expected to be substantial. Do not run it
automatically as part of tests or package generation. Start with one graph
family, one size, a small number of repetitions, and confirm the runtime and
output before scaling up.

## Statistical units and pairing

- Within a fixed graph skeleton, communication and area settings are repeated
  experimental conditions.
- Do not count the nine communication × area variants as nine independent
  graph draws.
- Pair algorithms on identical frozen instances and seed indices.
- For an overall comparison, aggregate paired conditions within each
  graph-skeleton cluster before applying cluster-level inferential tests.
- For family-by-size subgroup analyses, there are only five independent
  skeletons per cell. Treat subgroup tests as low-powered/exploratory; do not
  overstate p-values or claim broad generality.
- Report effect sizes and confidence intervals alongside p-values.
- Correct families of post-hoc comparisons for multiplicity (e.g. Holm).
- Treat the 12-task exact-gap results separately from 40/100-task results,
  where exhaustive optimum references are not supplied.

## Hyperparameter policy

The expanded suite is a benchmark/evaluation set, not a hyperparameter-tuning
set. Select algorithm parameters using separate development instances or a
clearly documented pilot. Freeze parameter files before the final runs.
Do not select the best seed or tune separately on the test instances.

## Recommended staged execution

1. Smoke: one family × one size × one profile combination, 3 repetitions.
2. Batch pilot: all 45 instances for one size, 5 repetitions.
3. Full size batch: all 225 instances for one size, 30 repetitions.
4. Repeat for the other sizes.
5. Analyze each batch and then perform the pre-specified combined analysis.

For 12-task runs, pass the expanded exact-reference archive. For 40- and
100-task runs, use `--no-exact-references` unless a separately proven reference
archive has been created.

## Limitations

Track A remains an area-constrained additive execution-plus-boundary-
communication objective. It is not a scheduling/makespan model. All generated
costs are synthetic. The results support claims about optimizer behaviour on
this controlled mathematical benchmark only; they do not establish universal
rankings for real CPU/FPGA platforms.
