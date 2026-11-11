# Time-budget calibration pilots

Two distinct timing protocols are preserved here. They share the same expanded synthetic suite and nine algorithms, but they use different clocks and answer different calibration questions. Their records must not be merged as though the budgets were interchangeable.

| Study | Main clock | Pilot budgets | Records | Main conclusion |
|---|---|---|---:|---|
| [`cpu_time/`](cpu_time/README.md) | `time.process_time_ns()` | 0.01, 0.05, 0.20 seconds | 1,215 | The effective CPU-time clock update cadence on the recorded Windows host was too coarse for the shortest budgets. |
| [`wall_time/`](wall_time/README.md) | `time.perf_counter_ns()` | 0.05, 0.20, 0.80 seconds | 1,395 | The elapsed-time clock showed 100 ns observed increments and practical deadline overshoot for the tested budgets. |

Both pilots use five selected graph skeletons per size and are descriptive calibration evidence. Neither is a confirmatory algorithm comparison. A full held-out time-budget study is not included in this repository snapshot.

## Selected timing figures

![Process CPU-time pilot ranks for 100 tasks](../../figures/cpu_time_pilot/rank_vs_budget_n100.png)

![Wall-time pilot mean ranks for 100 tasks](../../figures/wall_time_pilot/mean_rank_n100.png)

![Wall-time pilot throughput for 100 tasks](../../figures/wall_time_pilot/evaluations_per_second_n100.png)

![Wall-time 12-task optimum-hit rate](../../figures/wall_time_pilot/n12_optimum_hit_rate.png)
