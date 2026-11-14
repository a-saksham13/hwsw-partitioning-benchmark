# Track B experiment six-task exact-reference validation smoke

This is a bounded Track B experiment implementation check, not the full repeated exact-reference study.

## Scope

- All 80 six-task exact-reference instances in `references/track_b_exact_v1.json`.
- Every stored reference schedule was reloaded and re-evaluated with the canonical Track B evaluator; all instance hashes, feasibility results and makespans matched.
- List Scheduling and HEFT: one run per exact instance.
- GA and Tabu Search: one seeded run per instance at 30 and 100 candidate evaluations.
- Total algorithm result records: 480.

## Results

| Method | Budget | Mean optimality gap | Exact-hit rate | Feasible |
|---|---:|---:|---:|---:|
| List Scheduling | One pass | 1.1611% | 90.00% | 100% |
| HEFT-inspired | One pass | 0.1653% | 95.00% | 100% |
| GA | 30 | 0.0796% | 96.25% | 100% |
| GA | 100 | 0.0796% | 96.25% | 100% |
| Tabu Search | 30 | approximately 0% | 100.00% | 100% |
| Tabu Search | 100 | approximately 0% | 100.00% | 100% |

The stochastic methods were run with **one seed per instance** in this smoke. These figures only demonstrate that the algorithms produce feasible schedules and can be checked against exact references; they are not statistically stable algorithm rankings. In particular, the Tabu result is specific to these six-task instances, this seed and these low budgets. Do not generalize it to the 12- or 20-task suite.

The full default reference validation (`--budgets 100 500 --runs 5`) remains available through `hwswbench-validate-track-b` and was not completed as part of packaging because the higher evaluation count exceeded the short validation window used here.

## Reproduction

```bash
hwswbench-validate-track-b \
  --suite-root instances/track_b_v1 \
  --reference-file references/track_b_exact_v1.json \
  --output-dir validation/track_b_m9_exact \
  --budgets 30 100 --runs 1
```

The committed `exact_validation_runs.csv`, `exact_validation_summary.csv` and `validation_metadata.json` are the generated outputs for the smoke above.
