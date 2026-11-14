# Track B Algorithms And Benchmarking

Version: **Track B experiment / Track B v1.0**  
Parent project version: **0.10.0**

## 1. Scope

Track B experiment benchmarks four scheduling algorithms on the frozen Track B suite:

1. List Scheduling (constructive baseline)
2. HEFT-inspired scheduling (heterogeneous constructive baseline)
3. Genetic Algorithm (metaheuristic)
4. Tabu Search (metaheuristic)

All four methods operate on the Track B model and benchmark design Track B v1.0 model: one non-preemptive CPU core, one FPGA fabric with a cumulative area capacity, static task-to-domain mapping, DAG precedence constraints, and fixed cross-domain precedence lags. The makespan evaluator and suite are not changed by Track B experiment.

Track B results are separate from Track A. Their objective values have different meanings and must not be pooled or compared numerically.

## 2. Common schedule decoder and evaluator

`ScheduleBuilder` is the incremental form of the serial schedule generation scheme (SSGS) in `hwswbench.track_b.sgs`. It places a ready task at the earliest resource-feasible start time:

- CPU tasks use the earliest non-overlapping interval on the single CPU core.
- FPGA tasks use the earliest interval at which the task's area demand fits alongside active FPGA tasks.
- A task becomes ready only after all predecessors have been placed. Its release time includes each predecessor's cross-domain transfer lag when the two task modes differ.

The complete schedule is passed through `evaluate_schedule`, which independently checks task coverage, modes, precedence and transfer lags, CPU non-overlap, FPGA area capacity, and makespan. GA and Tabu Search count one evaluation for each decoded candidate schedule. Their initial HEFT schedule is counted as the first candidate evaluation.

## 3. Algorithm definitions

### 3.1 List Scheduling

A dynamic ready-list scheduler. Task priority is based on a bottom-level estimate using the faster of the CPU and FPGA execution times plus an expected transfer contribution (one half of each outgoing edge's transfer time). Ties prefer more descendants and then task ID. The task is mapped to its locally faster implementation; the shared schedule builder handles resource availability and capacity.

This is a simple critical-path/list baseline, not a global search method. It performs one constructive pass per instance.

### 3.2 HEFT-inspired scheduling

A Track B adaptation of Heterogeneous Earliest Finish Time (HEFT):

- Upward rank uses average CPU/FPGA execution time and expected edge transfer contribution (one half of the fixed transfer time).
- Among ready tasks, the largest upward rank is scheduled first.
- For the selected task, the CPU and FPGA earliest feasible finish times are computed against the current partial schedule. The mode with the smaller earliest finish time is selected.

The method is described as **HEFT-inspired** rather than a reproduction of textbook HEFT. Track B has one CPU core and a cumulative-area FPGA fabric, rather than a set of identical/independent processor slots.

### 3.3 Genetic Algorithm

A chromosome contains:

- one binary CPU/FPGA mode gene per task;
- one random-key priority per task.

A precedence-preserving Kahn decoder turns the random keys into a topological priority list. The shared SSGS decodes the mapping and order into a schedule. The GA uses tournament selection, uniform crossover, bit mutation, Gaussian priority-key mutation, and elitism. The default population size is 30.

### 3.4 Tabu Search

Tabu Search starts from a HEFT schedule. Its state contains the task-mode vector and random-key priorities. Its neighbourhood includes:

- single-task CPU/FPGA mode flips;
- sampled pairwise priority-key swaps.

It uses tabu attributes, randomized tabu tenure (default 5–12 iterations), aspiration when a move improves the global best, and seeded action ordering. Every candidate is decoded by the same precedence-preserving priority decoder and SSGS.

## 4. Frozen Track B benchmark

The Track B model and benchmark design suite remains frozen at 240 instances:

- 4 graph families: chain, fork-join, layered, sparse-random;
- 3 task sizes: 6, 12, 20;
- 2 communication profiles: low, high;
- 2 FPGA area profiles: tight, moderate;
- 5 independent graph replicates per family/size cell.

This yields 60 independent graph skeletons and four paired communication/area variants per skeleton. The manifest's `skeleton_id` is the statistical cluster. The 80 six-task instances have exhaustive exact references; n=12 and n=20 do not.

## 5. Experiment protocol

Default Track B experiment settings:

| Setting | Value |
|---|---:|
| Algorithms | 4 |
| Candidate-evaluation budgets (GA and Tabu) | 100, 500, 2,000 |
| Stochastic repetitions per instance/budget | 30 |
| GA population size | 30 |
| Constructive baseline repetitions | 1 per instance |

List Scheduling and HEFT are one-pass constructive methods. They are each run once per instance; their raw result is marked `budget_label=one_pass` and reused as a budget-independent baseline in analysis at each search budget. They are **not** represented as having received the same search-evaluation budget as GA and Tabu Search. Their runtime and objective values should also be discussed separately as constructive baselines.

The stochastic seed is paired by `(base_seed, instance_id, run_index)` across GA and Tabu Search and reused across evaluation budgets. Thus the same instance/run index uses the same numeric seed for both search algorithms and all budgets.

Expected full-run records:

- Constructive: 240 instances × 2 methods = 480 records.
- Search: 240 instances × 2 methods × 3 budgets × 30 runs = 43,200 records.
- **Total: 43,680 records.**

The full experiment is intentionally not run during Track B experiment packaging. Run it locally after the smoke test.

## 6. Exact-reference validation

`hwswbench-validate-track-b` evaluates all four Track B experiment methods on all 80 six-task exact-reference instances. The default validation uses 5 stochastic repetitions at budgets 100 and 500; constructive algorithms run once per instance.

Each reference is first reloaded and independently re-evaluated. Both the instance SHA-256 and reference schedule/makespan must match. Track B experiment algorithm results are then checked for feasibility and non-negative optimality gap. This is a validation subset, not a substitute for the full benchmark.

## 7. Statistical analysis

`hwswbench-analyze-track-b`:

1. validates result metadata, selected instances, manifest hashes, record keys, feasibility and expected run counts;
2. summarizes the stochastic runs by their per-instance median makespan; constructive baselines contribute their one-pass result;
3. computes per-instance relative gap to the best observed method at that instance and budget;
4. averages the four paired profile conditions within each graph skeleton;
5. uses the 60 graph skeletons as independent blocks for Friedman tests and paired Wilcoxon comparisons;
6. applies Holm correction globally across all pairwise comparisons and separately across all omnibus Friedman tests;
7. reports cluster-bootstrap 95% confidence intervals for mean relative gaps;
8. reports exact optimality gaps only for the six-task instances with proven references.

The relative gap to the best *observed* method is a comparative measure, not an optimality gap. Only the exact six-task references support optimality claims.

## 8. Commands

Install the project and analysis dependencies:

```bash
pip install -e ".[analysis,dev]"
```

### Exact-reference validation (recommended first)

```bash
hwswbench-validate-track-b \
  --suite-root instances/track_b_v1 \
  --reference-file references/track_b_exact_v1.json \
  --output-dir validation/track_b_m9_exact \
  --budgets 100 500 --runs 5
```

### Small development smoke suite

```bash
hwswbench-build-track-b-suite \
  --output-dir /tmp/track_b_m9_smoke \
  --master-seed 20261113 --sizes 6 --replicates 1

hwswbench-build-track-b-references \
  --suite-root /tmp/track_b_m9_smoke \
  --output /tmp/track_b_m9_smoke_refs.json --max-tasks 6

hwswbench-run-track-b \
  --suite-root /tmp/track_b_m9_smoke \
  --output-dir /tmp/track_b_m9_smoke_results \
  --budgets 10 25 --runs 3 --ga-population-size 8 \
  --reference-file /tmp/track_b_m9_smoke_refs.json

hwswbench-analyze-track-b \
  --results-dir /tmp/track_b_m9_smoke_results \
  --output-dir /tmp/track_b_m9_smoke_analysis \
  --bootstrap-draws 500
```

### Full frozen suite

```bash
hwswbench-run-track-b \
  --suite-root instances/track_b_v1 \
  --output-dir /tmp/track_b_results \
  --algorithms list_scheduling heft genetic_algorithm tabu_search \
  --budgets 100 500 2000 --runs 30 --base-seed 20261113 \
  --reference-file references/track_b_exact_v1.json

hwswbench-analyze-track-b \
  --results-dir /tmp/track_b_results \
  --output-dir analysis/track_b_m9_full
```

For upload, the raw `run_results.jsonl` and `experiment_metadata.json` are sufficient. The full convergence/schedule archive does not need to be duplicated elsewhere; each record already preserves the final schedule used for evaluation.

## 9. Limitations

- The communication model remains fixed edge-specific precedence lag; no shared bus/DMA contention is modelled.
- The FPGA is one cumulative-area resource pool; there is no reconfiguration or multiple FPGA partition model.
- List Scheduling and HEFT are one-pass baselines and are not budget-matched to the search methods.
- GA and Tabu use the same SSGS decoder; results therefore compare their search over mode/order encodings under that decoder, not every possible schedule.
- Exact references cover only six-task instances.
- The synthetic benchmark does not establish superiority on real application graphs.

## 10. Smoke artifacts included in the release

- `validation/track_b_m9_exact_smoke/` records the one-seed, 30/100-evaluation validation across all 80 exact six-task references. All 480 generated algorithm records are feasible and respect the exact references. These are explicitly smoke results, not confirmatory rankings.
- `validation/track_b_m9_runner_smoke/` and its `_analysis/` sibling are a 400-record runner/analyzer integration smoke using only the chain family at n=12 and n=20. They are not representative of the full benchmark.
