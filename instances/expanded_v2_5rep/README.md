# Expanded five-replicate synthetic benchmark suite

The expanded suite contains 675 frozen JSON instances across five graph families, three task sizes (12, 40, 100), three communication profiles, three hardware-area profiles, and five independent graph replicates per family and task size.

The design has 75 independent graph skeletons. Each skeleton is represented by nine paired communication/area conditions. Those conditions reuse the same task graph and paired task-cost data; they are repeated experimental conditions, not nine independent skeletons.

Exhaustive references are available for all 225 12-task instances in [`../../references/exact_optima_expanded_v2_5rep.json`](../../references/exact_optima_expanded_v2_5rep.json). The 40-task and 100-task instances have no exact reference in this release.

The master manifest is `manifest.json`. Its SHA-256 is `c18448382f4c171ef498003e74b7969d0831d5e1bb96c6bb580ce99701506d97`. The manifest and the instance JSON files should be preserved together when the suite is cited or redistributed.
