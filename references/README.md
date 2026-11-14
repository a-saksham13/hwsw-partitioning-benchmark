# Exact reference solutions

These files contain proven optimum values and corresponding assignments or schedules for the small-instance subsets where exhaustive enumeration completed.

| File | Benchmark | Coverage |
|---|---|---|
| `exact_optima_core_v1.json` | Track A core suite | All 90 twelve-task instances |
| `exact_optima_expanded_v2_5rep.json` | Track A expanded suite | All 225 twelve-task instances |
| `track_b_exact_v1.json` | Track B v1 | All 80 six-task instances |

An exact reference is a proven optimum only for the specific instance and model encoded in its matching suite. The Track A references do not establish optimality for 40- or 100-task instances; Track B references do not establish optimality for 12- or 20-task instances. The reference generators and validation procedures are part of the source code and are described in the documentation.
