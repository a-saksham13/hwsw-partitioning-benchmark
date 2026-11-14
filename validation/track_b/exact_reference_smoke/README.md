# Track B exact-reference validation check

This folder contains 480 records from a bounded validation run over all 80 frozen six-task instances with exhaustive exact references. All four Track B algorithms returned feasible schedules, and no schedule was better than its proven reference.

The stochastic algorithms used one seed per instance in this check. These records validate the implementation and evaluator integration; they are not statistically stable algorithm rankings. The full repeated experiment is stored separately under `results/track_b/`.
