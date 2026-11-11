# Analysis and plotting scripts

These scripts rebuild the consolidated evaluation-budget analysis from the three raw result archives. They do not rerun the optimisation algorithms.

## Dependencies

```bash
python -m pip install -r requirements-analysis.txt
```

## Rebuild analysis tables

```bash
python scripts/analyze_results.py \
  --m5 results/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/raw_archives/evaluation_budget_tabu_diversification.zip \
  --output-dir analysis \
  --permutations 50000
```

`--permutations 50000` reproduces the permutation count used in the packaged confirmatory analysis. Smaller values are useful only for software smoke tests and will not reproduce the published p-values.

## Rebuild convergence summaries

```bash
python scripts/analyze_convergence.py \
  --m5 results/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/raw_archives/evaluation_budget_tabu_diversification.zip \
  --analysis-dir analysis \
  --output analysis/heldout_convergence_summary.csv
```

## Regenerate the 21 evaluation-budget figures

```bash
python scripts/generate_plots.py \
  --analysis-dir analysis \
  --output-dir figures/evaluation_budget \
  --dpi 180
```

The scripts preserve the confirmatory held-out rule: the five calibration graph skeletons per task size and all nine paired profile variants are excluded from confirmatory analysis. Time-pilot data are analysed separately with `hwswbench-analyze-time`; see the CPU-time and wall-time directories under `results/time_budget_pilots/`.

The three scripts are intentionally standalone so the reported tables and figures can be rebuilt without importing private notebook state.
