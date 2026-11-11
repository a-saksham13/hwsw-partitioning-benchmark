"""CLI for regenerating summaries from archived raw run records."""

from __future__ import annotations

import argparse
import json

from .analysis import summarize_results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenerate HW/SW partitioning experiment summaries from JSONL"
    )
    parser.add_argument("run_results", help="Path to run_results.jsonl")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()
    print(json.dumps(summarize_results(args.run_results, args.output_dir), indent=2))


if __name__ == "__main__":
    main()
