# Analysis scripts

These scripts rebuild the consolidated Track A evaluation-budget analysis from the preserved raw ZIP archives. They stream JSONL members from the archives rather than requiring one large merged JSONL file.

## Requirements

Install the analysis dependencies:

```bash
python -m pip install -e ".[analysis]"
```

## Rebuild the Track A evaluation-budget tables

```bash
python scripts/analyze_results.py \
  --m5 results/track_a/evaluation_budget/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/track_a/evaluation_budget/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/track_a/evaluation_budget/raw_archives/evaluation_budget_tabu_diversification.zip \
  --output-dir /tmp/track_a_evaluation_analysis \
  --permutations 50000
```

The three input options retain their original command-line names for backward compatibility. They identify the baseline, local-search and diversified-Tabu archive groups; they are not separate problem definitions.

## Rebuild convergence summaries

```bash
python scripts/analyze_convergence.py \
  --m5 results/track_a/evaluation_budget/raw_archives/evaluation_budget_baseline_runs.zip \
  --m6 results/track_a/evaluation_budget/raw_archives/evaluation_budget_local_search_additions.zip \
  --m6-1 results/track_a/evaluation_budget/raw_archives/evaluation_budget_tabu_diversification.zip \
  --analysis-dir /tmp/track_a_evaluation_analysis \
  --output /tmp/track_a_evaluation_analysis/heldout_convergence_summary.csv
```

## Generate figures

```bash
python scripts/generate_plots.py \
  --analysis-dir /tmp/track_a_evaluation_analysis \
  --output-dir /tmp/track_a_evaluation_figures \
  --dpi 180
```

The archived tables and figures used for the final Track A comparison are already included under `results/track_a/evaluation_budget/`. Track A wall-time analysis and Track B analysis use the package command-line tools documented in [`../experiments/README.md`](../experiments/README.md).
