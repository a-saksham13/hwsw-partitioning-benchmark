# Track A confirmatory elapsed wall-time results

The final Track A wall-time comparison contains **356,400 run records** across nine algorithm variants, 180 held-out instances per task size, three budgets (0.05, 0.20 and 0.80 seconds), 30 stochastic repetitions and five deterministic timing repetitions.

## Raw archives

The source archive is split by task size so each included file remains below GitHub's 100 MB individual-file limit:

- `raw_archives/track_a_wall_time_confirmatory_n12.zip`
- `raw_archives/track_a_wall_time_confirmatory_n40.zip`
- `raw_archives/track_a_wall_time_confirmatory_n100.zip`

Each contains the original task-size `run_results.jsonl` and `experiment_metadata.json`. The original combined archive hash and all shard hashes are recorded in the research provenance and archive manifests.

## Main results

The best descriptive method changes with task size and budget. Mean rank and mean relative gap do not always identify the same method. The inferential unit is the graph skeleton: 20 independent skeletons per size, each with nine paired communication/area variants.

![Mean algorithm ranks for twelve-task Track A instances](analysis/mean_rank_n12.png)

![Mean algorithm ranks for forty-task Track A instances](analysis/mean_rank_n40.png)

![Mean algorithm ranks for one-hundred-task Track A instances](analysis/mean_rank_n100.png)

![Exact-optimum hit rates on twelve-task instances](analysis/n12_optimum_hit_rate.png)

![Objective-evaluation throughput by task size](analysis/evaluation_throughput_by_size.png)

The primary timing measure is elapsed wall time from `perf_counter_ns()`. Process CPU time is secondary because its resolution was coarse on the recorded Windows machine. Two extreme host-pause records remain in the raw data and are explicitly flagged. The sensitivity analysis excluding them leaves the mean ranks unchanged.

The detailed experimental design, statistical procedure and result tables are described in [`analysis/ANALYSIS_REPORT.md`](analysis/ANALYSIS_REPORT.md).
