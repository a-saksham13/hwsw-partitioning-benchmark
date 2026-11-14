# Track B synthetic benchmark suite v1

## Design

The independent `hwsw-track-b-synthetic-v1` suite has four DAG families, three task sizes, two transfer profiles, two FPGA capacity profiles and five graph replicates:

| Factor | Levels |
|---|---|
| Graph family | `chain`, `fork_join`, `layered`, `sparse_random` |
| Task count | 6, 12, 20 |
| Cross-domain transfer profile | `low`, `high` |
| FPGA area capacity | `tight`, `moderate` |
| Independent graph replicates | 5 per family/task-size cell |

Total: \(4\times3\times2\times2\times5=240\) instances from 60 independent graph skeletons. Each skeleton is paired across its four transfer/area settings. The exact-reference subset includes all 80 six-task instances.

## Generation

- Master seed: `20261113`.
- Generator: `track-b-synthetic-generator-v1.0`.
- Task CPU time: integer draw in [12, 48] time units.
- Task FPGA speedup: uniform draw in [1.15, 3.2]; FPGA duration is CPU duration divided by speedup.
- FPGA task area: integer draw in [1, 4] abstract area units.
- Edge base transfer time: uniform draw in [0.8, 3.5] time units.
- `low` multiplies base transfer time by 0.5; `high` multiplies it by 2.0.
- `tight` and `moderate` capacities are derived from total task area, while guaranteeing every task fits individually and making the two capacity levels distinct on the committed six-task-and-larger design.

Task attributes and DAG topology are shared across paired communication/area profiles for a given graph skeleton. Profile changes affect transfer times and FPGA capacity respectively.

All JSON files have SHA-256 entries in `manifest.json`. The frozen instance files and manifest, not the seed alone, are the cross-version reproduction source of truth.

## Exact references

All 80 six-task instances are solved by exhaustive enumeration of binary execution modes and every topological priority list, decoded by the Track B serial schedule generation scheme. The reference archive stores each best feasible schedule, makespan, instance hash, number of feasible mode assignments, number of topological orders, candidate schedules evaluated, and `optimality_proven=true` only on full completion.

No exact references are attempted for 12- or 20-task instances. The solver is for small-instance validation, not for Track B experiment algorithm evaluation at larger sizes.

## Build commands

```bash
hwswbench-build-track-b-suite \
  --output-dir instances/track_b_v1 \
  --master-seed 20261113 \
  --sizes 6 12 20 \
  --replicates 5

hwswbench-build-track-b-references \
  --suite-root instances/track_b_v1 \
  --output references/track_b_exact_v1.json \
  --max-tasks 6
```

A small development suite can be generated using `--sizes 6 --replicates 1 --families chain fork_join`.

## Cluster interpretation for Track B experiment

The independent unit for paired statistical analysis is the graph skeleton `(family, task size, replicate)`. Its four communication/area variants are repeated conditions, not four independent graph draws. There are 5 skeletons per family/task-size cell and 60 skeletons overall. Track B experiment must use cluster-aware inference or aggregate paired conditions within skeletons before inferential testing.
