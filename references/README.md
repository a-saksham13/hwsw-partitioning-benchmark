# Exact reference solutions

The JSON files in this folder provide exhaustive optimum assignments and objective decompositions for small benchmark instances.

- `exact_optima_core_v1.json`: exact references for the 90 12-task instances in the core suite.
- `exact_optima_expanded_v2_5rep.json`: exact references for all 225 12-task instances in the expanded suite.

The expanded reference file is paired with the expanded suite manifest. It is not a reference for the 40-task or 100-task instances. Exact references are obtained by enumerating every binary assignment for each 12-task instance; there are 2^12 = 4,096 possible assignments per instance.
