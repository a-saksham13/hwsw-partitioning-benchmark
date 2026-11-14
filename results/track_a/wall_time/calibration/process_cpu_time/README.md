# Process CPU-time calibration data

This exploratory dataset contains 1,215 records across five selected graph skeletons per task size, nine Track A algorithms and three process CPU-time budgets (0.01, 0.05 and 0.20 seconds). Stochastic methods use three repetitions; deterministic methods are recorded once.

The recorded Windows host exposed process CPU-time increments of approximately 15.625 ms, including zero-valued readings for runs with nonzero evaluator counts. The short limits therefore could not be measured reliably. These files are retained as clock diagnostics, not as evidence of equal CPU-time performance.

`raw/` contains the per-size run records and metadata. `analysis/` contains validation summaries, timing diagnostics and descriptive plots.
