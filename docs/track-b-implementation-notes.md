# Track B Implementation Notes

Version: **0.9.0**

## Delivered

Track B model and benchmark design adds an independent Track B scheduling model without modifying Track A:

- one non-preemptive CPU core;
- one FPGA fabric with cumulative area capacity and concurrent execution;
- static CPU/FPGA task placement;
- DAG precedence and fixed cross-domain transfer lags;
- a canonical makespan/feasibility evaluator;
- a serial schedule generation scheme (SSGS);
- an exhaustive exact small-instance reference solver;
- a paired 240-instance synthetic suite with SHA-256 manifest;
- 80 exact references for the six-task subset;
- unit tests, CLI tools, quickstart example and formal documentation.

## Architecture boundary

The transfer interface is deliberately idealized in v1.0: cross-domain communication is a fixed precedence lag and is not a separately contended resource. See [Track B problem formulation](track-b-problem-formulation.md) for the formal constraints and limitations.

## Frozen suite

The committed `instances/track_b_v1/manifest.json` contains 240 instances and 60 graph skeletons. Each skeleton has four paired communication/area variants. All instance hashes were verified against the manifest. The exact reference archive `references/track_b_exact_v1.json` contains 80 references for the six-task subset; every stored schedule was re-evaluated as feasible and its makespan matched the reference value.

## Validation

- Full project test suite: **110 passed**.
- Suite generation: 240/240 instances created.
- SHA-256 checks: 240/240 passed.
- Exact references: 80/80 completed with optimality proven.
- Exact reference schedules: 80/80 re-evaluated feasible with matching makespan.
- Paired-design checks: 60/60 skeletons contain four profile variants with shared task attributes and edge topology.
- Quickstart example: feasible schedule plus exact optimum output.

The exhaustive reference solver is only intended for small instances. Track B model and benchmark design does not implement or run Track B experiment scheduling heuristics or comparative experiments.

## Reproduce

```bash
pip install -e ".[dev]"
pytest -q
hwswbench-build-track-b-suite --output-dir instances/track_b_v1
hwswbench-build-track-b-references \
  --suite-root instances/track_b_v1 \
  --output references/track_b_exact_v1.json \
  --max-tasks 6
python examples/track_b_quickstart.py
```
