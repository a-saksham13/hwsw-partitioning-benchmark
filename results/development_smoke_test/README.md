# Development smoke-test data

This directory contains a small 52-record run used to check that the experiment runner, evaluator, exact-reference loading, and output writing work together.

It covers two frozen 12-task chain instances, five baseline methods, two evaluation budgets, and three stochastic repetitions (with the deterministic greedy method run once). All records succeeded and final assignments were feasible.

This small subset is a software integration check only. It is not part of the 310,590-record research total, does not support algorithm rankings, and should not be used as inferential evidence. The exact configuration is in `experiment_metadata.json`.
