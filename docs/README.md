# Documentation guide

The documents are organized by problem definition, benchmark design, algorithms and experimental method.

## Problem definitions

- [`track-a-problem-formulation.md`](track-a-problem-formulation.md): additive implementation and boundary-crossing communication cost under a hardware-area limit.
- [`track-b-problem-formulation.md`](track-b-problem-formulation.md): CPU/FPGA task mapping and scheduling with precedence, resource limits and makespan minimization.
- [`track-b-implementation-notes.md`](track-b-implementation-notes.md): design choices and implementation scope for the Track B evaluator and schedule builder.

## Benchmark design

- [`track-a-core-benchmark-design.md`](track-a-core-benchmark-design.md): original 270-instance Track A suite.
- [`track-a-expanded-benchmark-design.md`](track-a-expanded-benchmark-design.md): expanded 675-instance Track A suite.
- [`track-b-benchmark-suite-v1.md`](track-b-benchmark-suite-v1.md): separate 240-instance Track B suite.

## Algorithms and evaluation

- [`track-a-algorithm-baselines.md`](track-a-algorithm-baselines.md): initial Track A methods and evaluation conventions.
- [`track-a-additional-algorithms.md`](track-a-additional-algorithms.md): local-search and population-based additions to Track A.
- [`track-a-tabu-search-diversification.md`](track-a-tabu-search-diversification.md): original and diversified Tabu Search definitions and the calibration split.
- [`track-b-algorithms-and-benchmarking.md`](track-b-algorithms-and-benchmarking.md): List Scheduling, HEFT-inspired scheduling, GA and Tabu Search for Track B.

## Experiment protocols and validation

- [`track-a-evaluation-budget-protocol.md`](track-a-evaluation-budget-protocol.md): objective-evaluation-limited experiments.
- [`track-a-process-cpu-time-study.md`](track-a-process-cpu-time-study.md): process CPU-time mode and its measurement limitations.
- [`track-a-wall-time-study.md`](track-a-wall-time-study.md): elapsed wall-time mode, calibration, exclusions and confirmatory settings.
- [`track-b-small-instance-validation.md`](track-b-small-instance-validation.md): independent checks against the exact six-task references.
- The `track-a-*-exclusions*.txt` files list calibration instances excluded from confirmatory comparisons. They are machine-readable input files, not result tables.

## Research synthesis

The cross-track interpretation and artifact hashes are in [`../research/evidence_synthesis/`](../research/evidence_synthesis/README.md). These documents summarize the completed studies without combining the two tracks' different objective values.
