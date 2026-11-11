# Frozen benchmark instances

Two versioned synthetic suites are included. The JSON instance files and SHA-256 manifests are the reproducibility source of truth; a seed alone is not sufficient to guarantee identical instances across future generator changes.

| Suite | Independent replicates | Instances | Role |
|---|---:|---:|---|
| [`core_v1/`](core_v1/README.md) | 2 per graph family/task-size cell | 270 | Earlier controlled suite used for development and pilot work. |
| [`expanded_v2_5rep/`](expanded_v2_5rep/README.md) | 5 per graph family/task-size cell | 675 | Expanded suite used by the main nine-algorithm comparison and timing pilots. |

Both suites use five DAG families, task sizes 12/40/100, three communication profiles, and three hardware-area profiles. The expanded suite has 75 underlying graph skeletons. Each skeleton has nine paired communication/area variants; those variants must not be counted as independent graph draws.

The area-profile names indicate the available fraction of the total task hardware area. They do not guarantee that an optimum uses the entire capacity. The communication profiles are defined by the suite generator's normalized boundary-cost construction.
