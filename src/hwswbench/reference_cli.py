"""Generate exact optimum references for small instances in a frozen suite."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .algorithms import exact_enumeration
from .io import load_problem_json


def build_exact_references(
    suite_root: str | Path,
    output_path: str | Path,
    *,
    max_tasks: int = 12,
) -> dict:
    """Solve each suite instance up to ``max_tasks`` and write stable references.

    Machine-dependent runtime is intentionally excluded from the reference file.
    It belongs in experimental run logs, not in a deterministic optimum record.
    """
    root = Path(suite_root)
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    results = []

    for entry in manifest["instances"]:
        if entry["n_tasks"] > max_tasks:
            continue
        instance_path = root / entry["path"]
        digest = hashlib.sha256(instance_path.read_bytes()).hexdigest()
        if digest != entry["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {entry['instance_id']}")

        problem, _ = load_problem_json(instance_path)
        solution = exact_enumeration(problem, max_tasks=max_tasks)
        results.append(
            {
                "instance_id": entry["instance_id"],
                "instance_sha256": digest,
                "assignment": list(solution.assignment),
                "objective": solution.evaluation.objective,
                "execution_cost": solution.evaluation.execution_cost,
                "communication_cost": solution.evaluation.communication_cost,
                "hardware_area": solution.evaluation.hardware_area,
                "hardware_area_limit": problem.hw_area_limit,
                "feasible": solution.evaluation.feasible,
                "objective_evaluations": solution.evaluations,
                "optimality_proven": True,
            }
        )

    payload = {
        "reference_schema_version": 1,
        "suite_id": manifest["suite_id"],
        "model_version": manifest["model_version"],
        "solver": "exact_enumeration",
        "solver_scope": f"all suite instances with n_tasks <= {max_tasks}",
        "n_references": len(results),
        "runtime_seconds_recorded": False,
        "references": results,
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Build exact references for small benchmark instances")
    parser.add_argument("--suite-root", default="instances/core_v1")
    parser.add_argument("--output", default="references/exact_optima_core_v1.json")
    parser.add_argument("--max-tasks", type=int, default=12)
    args = parser.parse_args()

    payload = build_exact_references(args.suite_root, args.output, max_tasks=args.max_tasks)
    print(
        json.dumps(
            {"n_references": payload["n_references"], "output": args.output},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
