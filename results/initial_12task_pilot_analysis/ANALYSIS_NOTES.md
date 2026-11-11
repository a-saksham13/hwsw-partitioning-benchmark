# Statistical analysis notes

## Scope

- Raw records: 21780 (21780 successful, 0 failed).
- Algorithms: random_search, simulated_annealing, genetic_algorithm, binary_pso, greedy_improvement.
- Evaluation budgets: 120, 300.
- Primary inferential unit: paired graph skeleton (family, task count, replicate); the communication x area variants are collapsed within skeleton to avoid pseudoreplication.

## Interpretation safeguards

- A significant Friedman result only indicates that at least one algorithm differs; inspect corrected paired post-hoc tests and effect sizes.
- Primary Friedman p-values use 50,000 within-graph-cluster algorithm-label permutations (Monte Carlo plus-one correction); asymptotic chi-square p-values are retained as a sensitivity reference. Holm correction is applied across omnibus strata within each budget.
- Inferential tests are suppressed for strata with fewer than five independent graph skeletons; those strata remain descriptive. In this 12-task pilot, each graph-family stratum has only two independent skeletons.
- A non-significant result is not proof of equivalence.
- Instances sharing a graph skeleton are treated as paired profile variants, not independent samples; all nine profile variants are collapsed to one graph-cluster observation (three in communication/area strata).
- Performance profiles are descriptive at the frozen-instance level and relative to the best method among the algorithms included; changing that set changes the profile.
- Exact optimality gaps are available only for instances with proven references (the current archive covers 12-task instances).
- Runtime is machine-dependent and should remain secondary unless the machine and load are controlled.
- Feature correlations are exploratory and computed after collapsing to graph clusters; they are associations, not causal effects.
- This Track A objective is additive cost plus cut-edge penalty, not end-to-end makespan or a deployment-calibrated hardware model.

## Omnibus tests significant after Holm correction (adjusted p < 0.05)

- Budget 120, overall: Friedman statistic=25.04, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=4.939e-05, Kendall W=0.6259999999999998.
- Budget 120, communication_profile=balanced: Friedman statistic=17.36, permutation p=0.00054, Holm-adjusted permutation p=0.0006, asymptotic chi-square p=0.001645, Kendall W=0.43400000000000033.
- Budget 120, communication_profile=communication_dominant: Friedman statistic=14.11, permutation p=0.0003, Holm-adjusted permutation p=0.0006, asymptotic chi-square p=0.006967, Kendall W=0.3526315789473693.
- Budget 120, communication_profile=compute_dominant: Friedman statistic=27.44, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=1.62e-05, Kendall W=0.6859999999999999.
- Budget 120, area_profile=loose: Friedman statistic=20.4, permutation p=0.0001, Holm-adjusted permutation p=0.0003, asymptotic chi-square p=0.0004159, Kendall W=0.5100502512562817.
- Budget 120, area_profile=moderate: Friedman statistic=24.4, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=6.64e-05, Kendall W=0.6100000000000001.
- Budget 120, area_profile=tight: Friedman statistic=31.91, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=1.991e-06, Kendall W=0.7978723404255319.
- Budget 300, overall: Friedman statistic=34.51, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=5.87e-07, Kendall W=0.8626262626262626.
- Budget 300, communication_profile=balanced: Friedman statistic=30.37, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=4.113e-06, Kendall W=0.7592783505154641.
- Budget 300, communication_profile=communication_dominant: Friedman statistic=18.33, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=0.001066, Kendall W=0.4581395348837206.
- Budget 300, communication_profile=compute_dominant: Friedman statistic=35.42, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=3.814e-07, Kendall W=0.8854166666666667.
- Budget 300, area_profile=loose: Friedman statistic=28.56, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=9.607e-06, Kendall W=0.713978494623656.
- Budget 300, area_profile=moderate: Friedman statistic=33.63, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=8.863e-07, Kendall W=0.8408163265306123.
- Budget 300, area_profile=tight: Friedman statistic=33.65, permutation p=2e-05, Holm-adjusted permutation p=0.00014, asymptotic chi-square p=8.782e-07, Kendall W=0.8413043478260871.

## Overall paired post-hoc comparisons

Within-budget Holm p-values are shown alongside a stricter correction across all 20 overall comparisons over both budgets.

- At budget 120, simulated_annealing has lower cluster-level relative regret than its paired comparator (random_search vs simulated_annealing): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=1.000.
- At budget 120, genetic_algorithm has lower cluster-level relative regret than its paired comparator (random_search vs genetic_algorithm): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=1.000.
- At budget 120, binary_pso has lower cluster-level relative regret than its paired comparator (random_search vs binary_pso): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=1.000.
- At budget 120, greedy_improvement has lower cluster-level relative regret than its paired comparator (random_search vs greedy_improvement): within-budget/group adjusted p=0.04102; across-overall-budgets adjusted p=0.06445; rank-biserial A-minus-B=0.927.
- At budget 300, genetic_algorithm has lower cluster-level relative regret than its paired comparator (random_search vs genetic_algorithm): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=1.000.
- At budget 300, binary_pso has lower cluster-level relative regret than its paired comparator (random_search vs binary_pso): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=1.000.
- At budget 300, genetic_algorithm has lower cluster-level relative regret than its paired comparator (simulated_annealing vs genetic_algorithm): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=1.000.
- At budget 300, binary_pso has lower cluster-level relative regret than its paired comparator (simulated_annealing vs binary_pso): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=1.000.
- At budget 300, genetic_algorithm has lower cluster-level relative regret than its paired comparator (genetic_algorithm vs binary_pso): within-budget/group adjusted p=0.03125; across-overall-budgets adjusted p=0.07812; rank-biserial A-minus-B=-1.000.
- At budget 300, genetic_algorithm has lower cluster-level relative regret than its paired comparator (genetic_algorithm vs greedy_improvement): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=-1.000.
- At budget 300, binary_pso has lower cluster-level relative regret than its paired comparator (binary_pso vs greedy_improvement): within-budget/group adjusted p=0.01953; across-overall-budgets adjusted p=0.03906; rank-biserial A-minus-B=-1.000.
- The more conservative correction across all subgroup and overall pairwise tests is available in `pairwise_wilcoxon_tests.csv` as `holm_adjusted_p_value_all_groups`.

## Budget effects

- random_search: median improvement from 120 to 300 evaluations = 1.7599558894024447%.
- simulated_annealing: median improvement from 120 to 300 evaluations = 0.07838254961918605%.
- genetic_algorithm: median improvement from 120 to 300 evaluations = 1.369078214056676%.
- binary_pso: median improvement from 120 to 300 evaluations = 1.476243099319806%.
- greedy_improvement: median improvement from 120 to 300 evaluations = 0.0%.

## Reproducibility

See `analysis_report.json` for the method metadata and the CSV files for complete results.
