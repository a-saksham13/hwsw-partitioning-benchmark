"""CLI for Track B M9 statistical analysis."""

from __future__ import annotations

import argparse
import json

from .analysis import analyze_track_b_results


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Track B M9 result archive")
    parser.add_argument("--results-dir", default="results/track_b_m9")
    parser.add_argument("--output-dir", default="analysis/track_b_m9")
    parser.add_argument("--bootstrap-draws", type=int, default=5000)
    args = parser.parse_args()
    if args.bootstrap_draws < 100:
        parser.error("--bootstrap-draws must be at least 100")
    result = analyze_track_b_results(
        args.results_dir, args.output_dir, bootstrap_draws=args.bootstrap_draws
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
