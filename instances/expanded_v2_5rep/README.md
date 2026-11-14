# Track A expanded benchmark suite

This frozen suite contains 675 synthetic DAG instances across five graph families (`chain`, `fork_join`, `layered`, `sparse_random`, `dense_random`), three task sizes (12, 40 and 100), three communication profiles, three hardware-area profiles and five independent graph replicates.

Each graph skeleton is reused across the nine communication/area combinations. The nine resulting JSON instances are paired conditions, not nine independent graphs. The suite has 75 independent skeletons in total and 25 per task size.

All 225 twelve-task instances have exhaustive exact references in [`../../references/exact_optima_expanded_v2_5rep.json`](../../references/exact_optima_expanded_v2_5rep.json). No proven exact references are included for 40- or 100-task instances.

`manifest.json` records the generator configuration, seed, instance IDs and file hashes. The JSON files under `instances/` are the frozen inputs used by the Track A experiments.
