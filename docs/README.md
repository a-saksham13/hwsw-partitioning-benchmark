# Research documentation

This folder contains the formal problem definition, benchmark construction rules, algorithm descriptions, and experiment protocols.

| Document | Contents |
|---|---|
| [Problem formulation](problem-formulation.md) | Assignment variables, objective, hardware-area constraint, and modelling boundaries. |
| [Core benchmark suite](benchmark-suite-v1.md) | Generation rules and profile definitions for the 270-instance core suite. |
| [Expanded benchmark design](expanded-benchmark-design.md) | Five-replicate expanded suite, 675 frozen instances, and paired-design structure. |
| [Algorithm baselines](algorithm-baselines-v1.md) | Initial heuristic portfolio, exact references, and evaluator conventions. |
| [Additional search algorithms](additional-search-algorithms.md) | Tabu Search, FM-style refinement, and Iterated Hill Climbing. |
| [Tabu Search diversification](tabu-search-diversification.md) | Exchange moves, near-tie selection, calibration data, and held-out exclusions. |
| [Experiment protocol](experiment-protocol-v1.md) | Seeds, repetitions, budgets, output records, and summary definitions. |
| [Initial 12-task pilot](initial-12-task-pilot.md) | The early 90-instance pilot and its 21,780 run records. |
| [Process CPU-time budgeting](process-cpu-time-budgeting.md) | Separate CPU-time budget semantics and clock-resolution diagnosis. |
| [Wall-time budgeting and calibration](wall-time-budgeting-and-calibration.md) | High-resolution elapsed-time mode, calibration results, and candidate confirmatory protocol. |

The text files in this directory list the calibration instances and held-out exclusions. Their identifiers refer to the frozen expanded suite; they are not separate benchmark instances.
