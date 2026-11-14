"""CLI for M9 exact-reference validation."""

from __future__ import annotations

import argparse
import json

from .validation import validate_track_b_exact_references


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate M9 algorithms on Track B exact references")
    parser.add_argument("--suite-root", default="instances/track_b_v1")
    parser.add_argument("--reference-file", default="references/track_b_exact_v1.json")
    parser.add_argument("--output-dir", default="validation/track_b_m9_exact")
    parser.add_argument("--budgets", type=int, nargs="+", default=[100, 500])
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--base-seed", type=int, default=20261113)
    parser.add_argument("--ga-population-size", type=int, default=20)
    args = parser.parse_args()
    result = validate_track_b_exact_references(
        args.suite_root, args.reference_file, args.output_dir,
        budgets=tuple(args.budgets), runs=args.runs,
        base_seed=args.base_seed, ga_population_size=args.ga_population_size,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
