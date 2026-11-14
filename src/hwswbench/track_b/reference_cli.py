"""Build exact small-instance references for a frozen Track B suite."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .exact import exact_track_b_reference
from .io import load_track_b_problem_json, schedule_to_dict


def build_track_b_exact_references(
    suite_root: str | Path,
    output_path: str | Path,
    *,
    max_tasks: int = 6,
    max_schedules: int = 2_000_000,
) -> dict:
    root = Path(suite_root)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    results = []
    for entry in manifest["instances"]:
        if entry["n_tasks"] > max_tasks:
            continue
        instance_path = root / entry["path"]
        digest = sha256(instance_path.read_bytes()).hexdigest()
        if digest != entry["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {entry['instance_id']}")
        problem, _ = load_track_b_problem_json(instance_path)
        exact = exact_track_b_reference(
            problem,
            max_tasks=max_tasks,
            max_schedules=max_schedules,
        )
        results.append(
            {
                "instance_id": exact.instance_id,
                "instance_sha256": digest,
                "n_tasks": problem.n_tasks,
                "makespan": exact.makespan,
                "schedule": schedule_to_dict(exact.schedule),
                "mode_assignments_examined": exact.mode_assignments_examined,
                "topological_orders": exact.topological_orders,
                "schedules_evaluated": exact.schedules_evaluated,
                "optimality_proven": exact.optimality_proven,
            }
        )

    payload = {
        "reference_schema_version": 1,
        "track": "B",
        "suite_id": manifest["suite_id"],
        "model_version": manifest["model_version"],
        "solver": "exhaustive_mode_assignment_x_topological_priority_list_x_serial_sgs",
        "solver_scope": f"all suite instances with n_tasks <= {max_tasks}",
        "runtime_seconds_recorded": False,
        "n_references": len(results),
        "references": results,
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Build exact references for small Track B instances")
    parser.add_argument("--suite-root", default="instances/track_b_v1")
    parser.add_argument("--output", default="references/track_b_exact_v1.json")
    parser.add_argument("--max-tasks", type=int, default=6)
    parser.add_argument("--max-schedules", type=int, default=2_000_000)
    args = parser.parse_args()
    payload = build_track_b_exact_references(
        args.suite_root,
        args.output,
        max_tasks=args.max_tasks,
        max_schedules=args.max_schedules,
    )
    print(
        json.dumps(
            {
                "n_references": payload["n_references"],
                "output": args.output,
                "solver": payload["solver"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
