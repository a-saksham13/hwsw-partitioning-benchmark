# Core synthetic benchmark suite

This folder contains the frozen `hwsw-partitioning-core-v1` suite. It has 270 JSON instances: five graph families × three task sizes × three communication profiles × three hardware-area profiles × two graph replicates.

The core suite is the earlier two-replicate design. The expanded 675-instance suite is in [`../expanded_v2_5rep/`](../expanded_v2_5rep/README.md) and is used for the main nine-algorithm comparison.

`manifest.json` records instance identifiers and integrity information. The contents of `instances/` are frozen inputs; changing an instance requires a new suite version and manifest.
