# Core Benchmark Suite v1

## Purpose and scope

`hwsw-partitioning-core-v1` is a controlled **synthetic** benchmark suite for Track A, the static area-constrained additive-cost partitioning problem defined in `problem-formulation.md`.

It is designed to answer experimental questions about how graph topology, communication intensity, hardware-area capacity, and task count affect the behaviour of partitioning algorithms. It is not presented as a representative sample of all real embedded workloads. Application-derived benchmarks should be a separately documented suite extension.

## Factorial design

The default suite contains:

- **Graph family:** `chain`, `fork_join`, `layered`, `sparse_random`, `dense_random`.
- **Task count:** 12, 40, 100.
- **Communication profile:** `compute_dominant`, `balanced`, `communication_dominant`.
- **Hardware-area profile:** `tight`, `moderate`, `loose`.
- **Independent graph/cost replicates:** 2.

This yields `5 × 3 × 3 × 3 × 2 = 270` frozen instances.

The area-capacity fractions are 0.25, 0.50 and 0.75 of the sum of all task hardware-area costs. These names refer to the fraction of total accelerator area made available; whether a particular optimum actually saturates the constraint is an empirical result, not guaranteed by the label.

## Graph families

All graphs are DAGs and node IDs are in topological order.

- `chain`: one predecessor/successor chain. A simple low-branching reference case.
- `fork_join`: one source fans out to independent middle tasks, which join at one sink.
- `layered`: edges connect adjacent layers. Each task in a layer has at least one connection to the next layer; additional inter-layer edges are sampled.
- `sparse_random`: forward edges are sampled with probability approximately `4 / (n - 1)`, giving an expected undirected average degree near four for larger graphs.
- `dense_random`: forward edges are sampled with probability 0.28.

Random DAGs are controlled synthetic structures. They are not claimed to model a specific application domain.

## Task cost generation

Software execution costs are sampled uniformly from `[80, 120]` abstract time units. For each task, hardware speedup is sampled from a heterogeneous mixture:

- 75% probability: speedup uniformly sampled from `[1.25, 3.50]`;
- 25% probability: speedup uniformly sampled from `[0.55, 0.95]`.

The hardware execution cost is `sw_time / speedup`. Hardware area is sampled uniformly from `[8, 24]` abstract area units. This mixture creates both hardware-favourable and software-favourable tasks and avoids a benchmark in which hardware is automatically best for every task.

These distributions are transparent synthetic assumptions, not calibrated measurements from a specific FPGA or processor.

## Communication normalization

Let

`S+ = sum_i max(sw_time[i] - hw_time[i], 0)`

be the aggregate positive task-level cost saving from moving individually hardware-favourable tasks from software to hardware.

The communication profile defines `rho`:

| Profile | rho |
|---|---:|
| compute_dominant | 0.10 |
| balanced | 0.50 |
| communication_dominant | 1.50 |

The edge costs are normalized so that:

`0.5 × sum_e(comm_cost[e]) / S+ = rho`.

Equivalently, if one assumes a hypothetical 50% edge cut, its communication penalty is `rho × S+`. A small deterministic random variation is applied to individual edge weights, then normalized to preserve the profile total.

This is a reference scaling convention. It does not mean that an optimizer will produce a 50% cut, and it does not guarantee that communication actually dominates the realized objective. Always inspect the realized objective decomposition for each solution.

## Paired experimental design

For a fixed `(graph_family, task_count, replicate)` combination:

- task costs are held constant across all communication and area profiles;
- edge endpoints are held constant across all communication and area profiles;
- communication profiles change only edge weights;
- area profiles change only the hardware-area limit.

This supports paired comparisons: a change in an outcome can be attributed to the factor deliberately varied, subject to algorithm stochasticity.

## Reproducibility

The default generator uses master seed `20261027`. Component seeds are derived with SHA-256 rather than Python's salted `hash()`. The suite builder writes every instance as JSON and records its SHA-256 digest in `manifest.json`. Frozen JSON files are the source of truth; do not regenerate them when reproducing a published run unless intentionally creating a new suite version.

Build the default suite with:

```bash
hwswbench-build-suite --output-dir instances/core_v1
```

Or:

```bash
python -m hwswbench.suite_cli \
  --output-dir instances/core_v1 \
  --master-seed 20261027 \
  --sizes 12 40 100 \
  --replicates 2
```

A smaller development suite can be generated with a reduced size list and replicate count. It must not be confused with the full v1 suite.

## Recommended use

- Use 12-task instances for exact enumeration reference solutions (`2^12 = 4096` assignments).
- Use 40- and 100-task instances for heuristic/metaheuristic scaling experiments.
- Run each stochastic optimizer with multiple independent algorithm seeds on every frozen instance.
- Tune hyperparameters on a designated development subset; report final results on held-out instance seeds.
- Record raw run-level outputs and all failures/infeasible results.
- Compare algorithms only within the same model track and objective definition.

## Known limitations

- Synthetic timing and area distributions are not hardware measurements.
- The current objective is additive cost, not schedule makespan.
- Communication costs are symmetric and charged per crossing edge.
- CPU/FPGA contention, task parallelism, DMA, memory hierarchy, energy and reconfiguration are excluded.
- The topology families intentionally span simple extremes; they do not establish application representativeness.

Any change to the problem definition or generator that alters the interpretation of results should create a new model or suite version.

## Exact reference solutions

The repository includes exact optimum records for every 12-task instance in `references/exact_optima_core_v1.json`. Each record is tied to the SHA-256 hash of its input instance and includes the assignment, objective decomposition, feasibility and the number of evaluated assignments. Runtime is excluded because it is machine-dependent.

Regenerate the reference file with:

```bash
hwswbench-build-exact-references \
  --suite-root instances/core_v1 \
  --output references/exact_optima_core_v1.json \
  --max-tasks 12
```

These references are intended for correctness checks and optimality-gap calculations. They do not replace independent verification of a solver's returned assignment.

## Generation audit (current frozen release)

A structural audit of the generated manifest confirms 270 instances, evenly distributed across the five graph families (54 each), three task counts (90 each), three communication profiles (90 each), and three area profiles (90 each). All 270 instance-file SHA-256 digests match the manifest.

The 90 twelve-task instances were exhaustively solved and archived in `references/exact_optima_core_v1.json`. In this synthetic sample, all-software is optimal for 0/30 compute-dominant cases, 0/30 balanced cases, and 15/30 communication-dominant cases. This is a sanity-check observation about the current generator parameters, not an empirical claim about real embedded workloads and not a result comparing heuristic algorithms.
