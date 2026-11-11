"""CLI for statistical analysis and plots of benchmark experiment archives."""

from __future__ import annotations

import argparse
import json

from .research_analysis import analyze_experiment


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Statistically analyze HW/SW partitioning benchmark run records"
    )
    parser.add_argument("run_results", help="Path to run_results.jsonl")
    parser.add_argument("--output-dir", default="analysis")
    parser.add_argument("--suite-root", default=None,
                        help="Optional frozen suite path for graph-feature correlations")
    parser.add_argument("--no-plots", action="store_true")
    parser.add_argument(
        "--exclude-instance-ids-file",
        default=None,
        help="Newline-delimited instance IDs to exclude before confirmatory analysis",
    )
    args = parser.parse_args()
    result = analyze_experiment(
        args.run_results,
        args.output_dir,
        suite_root=args.suite_root,
        make_plots=not args.no_plots,
        exclude_instance_ids_file=args.exclude_instance_ids_file,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
