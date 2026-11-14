# Statistical analysis notes

## Scope

- Raw records: 52 (52 successful, 0 failed).
- Algorithms: random_search, simulated_annealing, genetic_algorithm, binary_pso, greedy_improvement.
- Evaluation budgets: 120, 300.
- Primary inferential unit: paired graph skeleton (family, task count, replicate); the communication x area variants are collapsed within skeleton to avoid pseudoreplication.

## Interpretation safeguards

- A significant Friedman result only indicates that at least one algorithm differs; inspect corrected paired post-hoc tests and effect sizes.
- A non-significant result is not proof of equivalence.
- Instances sharing a graph skeleton are treated as paired profile variants, not independent samples; all nine profile variants are collapsed to one graph-cluster observation (three in communication/area strata).
- Performance profiles are descriptive at the frozen-instance level and relative to the best method among the algorithms included; changing that set changes the profile.
- Exact optimality gaps are available only for instances with proven references (the current archive covers 12-task instances).
- Runtime is machine-dependent and should remain secondary unless the machine and load are controlled.
- Feature correlations are exploratory and computed after collapsing to graph clusters; they are associations, not causal effects.
- This Track A objective is additive cost plus cut-edge penalty, not end-to-end makespan or a deployment-calibrated hardware model.

## Omnibus tests significant after Holm correction (adjusted p < 0.05)

- None in the analyzed data.

## Budget effects

- random_search: median improvement from 120 to 300 evaluations = 1.6905649342529423%.
- simulated_annealing: median improvement from 120 to 300 evaluations = 0.0%.
- genetic_algorithm: median improvement from 120 to 300 evaluations = 2.4649610898928334%.
- binary_pso: median improvement from 120 to 300 evaluations = 0.6326452209516009%.
- greedy_improvement: median improvement from 120 to 300 evaluations = 0.0%.

## Reproducibility

See `analysis_report.json` for the method metadata and the CSV files for complete results.
