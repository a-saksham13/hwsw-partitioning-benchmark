"""CLI for generating the versioned core benchmark suite."""

from __future__ import annotations

import argparse
import json

from .suite import DEFAULT_REPLICATES, DEFAULT_SIZES, build_core_suite


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the HW/SW partitioning core benchmark suite")
    parser.add_argument("--output-dir", default="instances/core_v1")
    parser.add_argument("--master-seed", type=int, default=20261027)
    parser.add_argument("--sizes", type=int, nargs="+", default=list(DEFAULT_SIZES))
    parser.add_argument("--replicates", type=int, default=DEFAULT_REPLICATES)
    args = parser.parse_args()

    manifest = build_core_suite(
        args.output_dir,
        master_seed=args.master_seed,
        sizes=args.sizes,
        replicates=args.replicates,
    )
    print(
        json.dumps(
            {
                "suite_id": manifest["suite_id"],
                "output_dir": args.output_dir,
                "n_instances": manifest["design"]["n_instances"],
                "manifest": f"{args.output_dir}/manifest.json",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
