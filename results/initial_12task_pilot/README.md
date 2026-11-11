# Initial 12-task pilot run archive

This directory contains the raw run-level data for an early Track A pilot. It includes 90 frozen 12-task instances: five graph families × two independent graph skeletons × three communication profiles × three hardware-area profiles.

The nine profile variants associated with each skeleton are paired experimental conditions, so the pilot has 10 independent graph-skeleton clusters. The five algorithms were evaluated at objective-evaluation budgets 120 and 300. Stochastic methods used 30 repetitions; deterministic Greedy Improvement was run once.

The archive contains **21,780 run records** and 4,542,750 optimizer objective evaluations. All recorded runs succeeded and returned feasible final assignments. The pilot is useful as an early comparison and integration check, but its 10 independent skeletons are too few to support broad claims. The expanded evaluation in the main report is the primary confirmatory comparison.

Files include `run_results.jsonl` (canonical run-level records), `convergence.jsonl` (best-so-far checkpoints), `run_results.csv`, descriptive summary tables, experiment metadata, and per-batch metadata and hashes.
