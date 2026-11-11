# Diversified Tabu Search

## Motivation

The original `tabu_search` method often converged to the same final assignment across repeated runs on the larger benchmark instances. On the held-out 100-task cases, the original method produced only one distinct final assignment in each 30-run group at both evaluation budgets. This made it useful to test whether a broader neighbourhood and controlled randomization could increase search diversity.

The diversified method is registered separately as `tabu_search_diversified`. The original `tabu_search` implementation and its archived results remain unchanged, allowing a direct paired comparison.

## Search changes

The diversified method retains the original Tabu Search flow and adds two mechanisms:

1. **Sampled exchange moves:** when the admissible one-task neighbourhood contains no improving move, the method samples up to 12 one-for-one exchanges between a hardware-assigned task and a software-assigned task. An exchange is considered only when the resulting assignment satisfies the hardware-area limit.
2. **Seeded near-tie selection:** it can make a seeded randomized choice among admissible moves whose objective values are within a 0.05% relative tolerance of the best candidate.

The defaults are:

```json
{
  "tabu_tenure": 7,
  "tenure_jitter": 2,
  "swap_candidates": 12,
  "move_tolerance_fraction": 0.0005
}
```

The additional search is still subject to the same objective-evaluation cap. The method does not change the problem objective or the feasibility rule.

## Calibration and held-out comparison

The diversification parameters were checked on a small set of representative instances. Those graph skeletons, including all nine paired communication/area variants for each skeleton, were excluded from the confirmatory comparison. The held-out set therefore contains 180 instances and 20 independent graph skeletons per task size.

The held-out unique-assignment counts below are means over instances. Each algorithm has 30 runs per instance and budget.

| Tasks | Evaluations | Original Tabu | Diversified Tabu |
|---:|---:|---:|---:|
| 12 | 120 | 1.322 | 1.333 |
| 12 | 300 | 1.661 | 1.517 |
| 40 | 400 | 1.011 | 2.156 |
| 40 | 1,000 | 2.411 | 6.694 |
| 100 | 1,000 | 1.000 | 7.450 |
| 100 | 2,500 | 1.000 | 10.372 |

Diversified Tabu substantially increases the number of distinct final assignments on the larger task sizes. That is evidence of greater search diversity, not evidence by itself of better objective quality.

## Objective-quality comparison

The direct comparison pairs the two Tabu variants by instance, budget, run index, and random seed. Run-level differences are aggregated first within instance and then within graph skeleton. The reported p-values use a Wilcoxon signed-rank test across 20 held-out graph skeletons, with Holm correction across the six size/budget settings.

The table uses the convention that a **positive** mean percentage improvement favours diversified Tabu.

| Tasks | Evaluations | Mean paired improvement | 95% cluster-bootstrap interval | Diversified better / original better / tie skeletons | Holm-adjusted p |
|---:|---:|---:|---:|---:|---:|
| 12 | 120 | -0.152% | [-0.414%, 0.026%] | 8 / 10 / 2 | 0.858 |
| 12 | 300 | -0.164% | [-0.360%, 0.015%] | 9 / 9 / 2 | 0.858 |
| 40 | 400 | -0.036% | [-0.085%, 0.023%] | 4 / 14 / 2 | 0.111 |
| 40 | 1,000 | +0.015% | [-0.059%, 0.082%] | 13 / 7 / 0 | 0.858 |
| 100 | 1,000 | -0.068% | [-0.135%, -0.020%] | 0 / 20 / 0 | 0.000011 |
| 100 | 2,500 | -0.089% | [-0.177%, -0.022%] | 4 / 16 / 0 | 0.053444 |

No consistent quality improvement is established. Original Tabu is significantly better at 100 tasks and 1,000 evaluations after correction. At 100 tasks and 2,500 evaluations, the difference narrowly misses the adjusted 0.05 threshold. The original Tabu method is therefore retained as the stronger default for this benchmark; diversified Tabu remains useful as a higher-diversity search variant.

## Reproducibility artifacts

- The two algorithm identifiers are separate in all raw result records.
- The calibration exclusion IDs are listed in [`tabu_calibration_exclusions.txt`](tabu_calibration_exclusions.txt).
- The direct paired results are in [`analysis/tabu_paired_run_comparisons.csv`](../analysis/tabu_paired_run_comparisons.csv), [`analysis/tabu_direct_comparison_heldout.csv`](../analysis/tabu_direct_comparison_heldout.csv), and [`analysis/tabu_direct_comparison_by_skeleton.csv`](../analysis/tabu_direct_comparison_by_skeleton.csv).
- Assignment diversity is summarized in [`analysis/tabu_assignment_diversity_heldout.csv`](../analysis/tabu_assignment_diversity_heldout.csv).
- The implementation and tests are in `src/hwswbench/advanced_algorithms.py` and `tests/test_advanced_algorithms.py`.
