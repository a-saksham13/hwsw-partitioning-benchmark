# Research figures

The plots are grouped by study type. Every figure is generated from the archived run data or the packaged derived analysis tables. The explanatory model schematic is hand-drawn for the repository and is not a benchmark output.

## Main evaluation-budget comparison

The full set contains 21 figures, covering algorithm ranks, performance profiles, exact gaps on 12-task instances, Tabu diversity, runtime-quality summaries, profile sensitivity, and convergence. See the [figure guide](EVALUATION_BUDGET_FIGURE_GUIDE.md) for the definitions and interpretation cautions.

![Mean ranks for the 40-task comparison](evaluation_budget/01_mean_ranks_n40.png)

![Performance profiles for the 100-task comparison](evaluation_budget/02_performance_profiles_n100.png)

![Exact optimality gaps for held-out 12-task instances](evaluation_budget/03_n12_exact_optimality_gaps.png)

![Assignment diversity of the two Tabu variants](evaluation_budget/04_tabu_assignment_diversity.png)

![Convergence summary for the 100-task comparison](evaluation_budget/08_convergence_n100.png)

## Earlier 12-task pilot

Seven figures summarize the early five-algorithm pilot. The inference is limited by ten independent graph skeletons.

![Performance profiles from the initial pilot](initial_pilot/performance_profiles.png)

![Convergence progress from the initial pilot](initial_pilot/convergence_progress.png)

## Time-budget calibration pilots

The process-CPU-time and elapsed wall-time figures are descriptive calibration summaries over five selected graph skeletons per task size. They are not confirmatory rankings.

![Process CPU-time pilot ranks for 100 tasks](cpu_time_pilot/rank_vs_budget_n100.png)

![Wall-time pilot mean ranks for 100 tasks](wall_time_pilot/mean_rank_n100.png)

![Wall-time pilot evaluations per second for 100 tasks](wall_time_pilot/evaluations_per_second_n100.png)

## File groups

| Folder | Contents |
|---|---|
| [`evaluation_budget/`](evaluation_budget/) | 21 figures from the main nine-algorithm evaluation-count comparison. |
| [`initial_pilot/`](initial_pilot/) | Seven plots from the earlier 12-task pilot. |
| [`cpu_time_pilot/`](cpu_time_pilot/) | Process-CPU-time pilot ranks at all three task sizes. |
| [`wall_time_pilot/`](wall_time_pilot/) | Wall-time pilot ranks, evaluation throughput, and 12-task optimum-hit rates. |
| [`problem_model.png`](problem_model.png) | Explanatory schematic of task assignments and boundary communication costs. |
