"""CLI for building the separate Track B synthetic benchmark suite."""

from __future__ import annotations

import argparse
import json

from .synthetic import DEFAULT_REPLICATES, DEFAULT_SIZES, GRAPH_FAMILIES, build_track_b_suite


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Track B scheduling benchmark suite")
    parser.add_argument("--output-dir", default="instances/track_b_v1")
    parser.add_argument("--master-seed", type=int, default=20261113)
    parser.add_argument("--sizes", type=int, nargs="+", default=list(DEFAULT_SIZES))
    parser.add_argument("--replicates", type=int, default=DEFAULT_REPLICATES)
    parser.add_argument("--families", nargs="+", default=list(GRAPH_FAMILIES))
    args = parser.parse_args()
    manifest = build_track_b_suite(
        args.output_dir,
        master_seed=args.master_seed,
        sizes=tuple(args.sizes),
        replicates=args.replicates,
        families=tuple(args.families),
    )
    print(
        json.dumps(
            {
                "suite_id": manifest["suite_id"],
                "output_dir": args.output_dir,
                "n_instances": manifest["design"]["n_instances"],
                "n_skeletons": manifest["design"]["n_skeletons"],
                "manifest": f"{args.output_dir}/manifest.json",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
