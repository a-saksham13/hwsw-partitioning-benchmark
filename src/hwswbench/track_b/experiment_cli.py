"""CLI for reproducible Track B M9 experiments."""

from __future__ import annotations

import argparse
import json

from .experiment import ALGORITHMS, DEFAULT_BUDGETS, DEFAULT_RUNS, run_track_b_experiments
from .synthetic import GRAPH_FAMILIES


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Track B scheduling experiments")
    parser.add_argument("--suite-root", default="instances/track_b_v1")
    parser.add_argument("--output-dir", default="results/track_b_m9")
    parser.add_argument("--algorithms", nargs="+", choices=ALGORITHMS, default=list(ALGORITHMS))
    parser.add_argument("--budgets", type=int, nargs="+", default=list(DEFAULT_BUDGETS))
    parser.add_argument("--runs", type=int, default=DEFAULT_RUNS)
    parser.add_argument("--base-seed", type=int, default=20261113)
    parser.add_argument("--task-sizes", type=int, nargs="+")
    parser.add_argument("--graph-families", nargs="+", choices=GRAPH_FAMILIES)
    parser.add_argument("--reference-file", default="references/track_b_exact_v1.json")
    parser.add_argument("--limit-instances", type=int, help="development smoke-test limit")
    parser.add_argument("--ga-population-size", type=int, default=30)
    args = parser.parse_args()
    metadata = run_track_b_experiments(
        args.suite_root,
        args.output_dir,
        algorithms=tuple(args.algorithms),
        budgets=tuple(args.budgets),
        runs=args.runs,
        base_seed=args.base_seed,
        task_sizes=tuple(args.task_sizes) if args.task_sizes else None,
        graph_families=tuple(args.graph_families) if args.graph_families else None,
        reference_file=args.reference_file,
        limit_instances=args.limit_instances,
        ga_population_size=args.ga_population_size,
    )
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
