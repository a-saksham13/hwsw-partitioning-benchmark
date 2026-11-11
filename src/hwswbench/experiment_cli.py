"""Command-line interface for reproducible benchmark experiments."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from .experiment import (
    ALGORITHM_FUNCTIONS,
    DEFAULT_ALGORITHMS,
    run_experiment,
)


def _load_algorithm_params(path: str | None) -> dict | None:
    if path is None:
        return None
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"Could not load algorithm parameter JSON: {error}") from error
    if not isinstance(payload, dict):
        raise SystemExit("Algorithm parameter JSON must be an object keyed by algorithm name")
    for name, parameters in payload.items():
        if name not in ALGORITHM_FUNCTIONS or not isinstance(parameters, dict):
            raise SystemExit(f"Invalid algorithm parameter section: {name!r}")
    return payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run reproducible evaluation-, CPU-time- or wall-time-budgeted HW/SW partitioning experiments"
    )
    parser.add_argument("--suite-root", default="instances/core_v1")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--algorithms", nargs="+", choices=tuple(ALGORITHM_FUNCTIONS),
                        default=list(DEFAULT_ALGORITHMS))
    parser.add_argument("--budget-mode", choices=("evaluations", "cpu_time", "wall_time"), default="evaluations")
    parser.add_argument("--budgets", nargs="+", type=int, default=[1_000, 5_000],
                        help="Objective-evaluation budgets (evaluation mode)")
    parser.add_argument("--time-budgets-seconds", nargs="+", type=float, default=None,
                        help="Primary time budgets in seconds (cpu_time or wall_time mode)")
    parser.add_argument("--max-evaluations-safety-cap", type=int, default=5_000_000,
                        help="Hard evaluation-count safety cap for either time-budget mode")
    parser.add_argument("--runs", type=int, default=30,
                        help="Independent repetitions per stochastic algorithm")
    parser.add_argument("--deterministic-timing-repeats", type=int, default=None,
                        help="Deterministic timing repeats (defaults to 5 in wall_time mode; cpu_time preserves --runs)")
    parser.add_argument("--base-seed", type=int, default=20261029)
    parser.add_argument("--graph-families", nargs="+")
    parser.add_argument("--task-sizes", nargs="+", type=int)
    parser.add_argument("--communication-profiles", nargs="+")
    parser.add_argument("--area-profiles", nargs="+")
    parser.add_argument("--instance-ids", nargs="+")
    parser.add_argument("--exclude-instance-ids-file", default=None,
                        help="Newline-delimited instance IDs excluded before execution")
    parser.add_argument("--limit-instances", type=int)
    parser.add_argument("--reference-file", default="references/exact_optima_core_v1.json")
    parser.add_argument(
        "--no-exact-references", action="store_true",
        help="Do not load proven optima or report optimality gaps (for custom suites)"
    )
    parser.add_argument("--algorithm-params", default=None,
                        help="Optional JSON file with per-algorithm parameter overrides")
    parser.add_argument("--max-convergence-points", type=int, default=51)
    parser.add_argument("--overwrite", action="store_true")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    output_dir = args.output_dir
    if output_dir is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        output_dir = str(Path("results") / f"experiment_{timestamp}")

    result = run_experiment(
        suite_root=args.suite_root,
        output_dir=output_dir,
        algorithms=args.algorithms,
        budgets=args.budgets if args.budget_mode == "evaluations" else None,
        budget_mode=args.budget_mode,
        time_budgets_seconds=args.time_budgets_seconds,
        max_evaluations_safety_cap=args.max_evaluations_safety_cap,
        n_runs=args.runs,
        deterministic_timing_repeats=args.deterministic_timing_repeats,
        base_seed=args.base_seed,
        graph_families=args.graph_families,
        task_sizes=args.task_sizes,
        communication_profiles=args.communication_profiles,
        area_profiles=args.area_profiles,
        instance_ids=args.instance_ids,
        exclude_instance_ids_file=args.exclude_instance_ids_file,
        limit_instances=args.limit_instances,
        reference_path=None if args.no_exact_references else args.reference_file,
        algorithm_params=_load_algorithm_params(args.algorithm_params),
        max_convergence_points=args.max_convergence_points,
        overwrite=args.overwrite,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
