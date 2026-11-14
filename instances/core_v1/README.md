# hwsw-partitioning-core-v1 frozen instances

This directory contains the frozen synthetic Track A benchmark instances and `manifest.json`.

- `manifest.json` lists every instance, its factors, relative path and SHA-256 digest.
- `instances/*.json` contains the exact task costs, edge weights and hardware-area limit used by the evaluator.
- The suite has 270 instances: 5 graph families × 3 task counts × 3 communication profiles × 3 area profiles × 2 replicates.
- The exact optimum reference archive for the 90 twelve-task instances is in `../../references/exact_optima_core_v1.json`.

Do not edit these JSON files in place. If the generator or model definition changes, create and document a new suite/model version. Reproduce the suite using `hwswbench-build-suite --output-dir instances/core_v1` from the project root, then compare the manifest hashes.
