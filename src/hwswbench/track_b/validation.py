"""Run all four M9 algorithms against the frozen six-task exact references."""

from __future__ import annotations

import csv
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter
from typing import Any

from .algorithms import genetic_algorithm, heft_scheduling, list_scheduling, tabu_search
from .evaluate import evaluate_schedule
from .io import load_track_b_problem_json, schedule_from_dict
from .experiment import _stable_seed


def validate_track_b_exact_references(
    suite_root: str | Path,
    reference_file: str | Path,
    output_dir: str | Path,
    *,
    budgets: tuple[int, ...] = (100, 500),
    runs: int = 5,
    base_seed: int = 20261113,
    ga_population_size: int = 20,
) -> dict[str, Any]:
    if runs < 1 or not budgets or any(value < 1 for value in budgets):
        raise ValueError("runs and all evaluation budgets must be positive")
    root = Path(suite_root)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    manifest_hash = sha256((root / "manifest.json").read_bytes()).hexdigest()
    reference_path = Path(reference_file)
    reference_hash = sha256(reference_path.read_bytes()).hexdigest()
    reference_payload = json.loads(reference_path.read_text(encoding="utf-8"))
    if reference_payload.get("track") != "B" or reference_payload.get("suite_id") != manifest.get("suite_id"):
        raise ValueError("exact references do not belong to the supplied Track B suite")

    manifest_by_id = {item["instance_id"]: item for item in manifest["instances"]}
    started_all = perf_counter()
    run_rows: list[dict[str, Any]] = []
    for ref in reference_payload["references"]:
        if not ref.get("optimality_proven", False):
            raise ValueError(f"reference is not proven exact: {ref['instance_id']}")
        item = manifest_by_id.get(ref["instance_id"])
        if item is None:
            raise ValueError(f"reference instance missing from manifest: {ref['instance_id']}")
        instance_path = root / item["path"]
        digest = sha256(instance_path.read_bytes()).hexdigest()
        if digest != item["sha256"] or digest != ref["instance_sha256"]:
            raise ValueError(f"instance hash mismatch for exact reference {ref['instance_id']}")
        problem, _ = load_track_b_problem_json(instance_path)
        exact = float(ref["makespan"])
        ref_eval = evaluate_schedule(problem, schedule_from_dict(ref["schedule"]))
        if not ref_eval.feasible or ref_eval.makespan is None or abs(ref_eval.makespan - exact) > 1e-8:
            raise ValueError(f"stored exact schedule failed canonical re-evaluation: {ref['instance_id']}")

        deterministic = (list_scheduling(problem), heft_scheduling(problem))
        for result in deterministic:
            evaluation = evaluate_schedule(problem, result.schedule)
            gap = (result.makespan - exact) / exact * 100.0
            if not evaluation.feasible or gap < -1e-7:
                raise RuntimeError(f"invalid {result.algorithm} result on {problem.name}")
            run_rows.append({
                "instance_id": problem.name, "skeleton_id": item["skeleton_id"],
                "graph_family": item["graph_family"], "algorithm": result.algorithm,
                "budget_evaluations": None, "run_index": 0, "seed": None,
                "makespan": result.makespan, "exact_makespan": exact,
                "optimality_gap_pct": max(0.0, gap), "feasible": evaluation.feasible,
                "evaluations": result.evaluations, "runtime_seconds": result.runtime_seconds,
            })

        for algorithm in ("genetic_algorithm", "tabu_search"):
            for budget in budgets:
                for run_index in range(runs):
                    seed = _stable_seed(base_seed, problem.name, run_index)
                    if algorithm == "genetic_algorithm":
                        result = genetic_algorithm(
                            problem, seed=seed, evaluation_budget=budget,
                            population_size=ga_population_size,
                        )
                    else:
                        result = tabu_search(problem, seed=seed, evaluation_budget=budget)
                    evaluation = evaluate_schedule(problem, result.schedule)
                    gap = (result.makespan - exact) / exact * 100.0
                    if not evaluation.feasible or gap < -1e-7:
                        raise RuntimeError(f"invalid {algorithm} result on {problem.name}")
                    run_rows.append({
                        "instance_id": problem.name, "skeleton_id": item["skeleton_id"],
                        "graph_family": item["graph_family"], "algorithm": algorithm,
                        "budget_evaluations": budget, "run_index": run_index, "seed": seed,
                        "makespan": result.makespan, "exact_makespan": exact,
                        "optimality_gap_pct": max(0.0, gap), "feasible": evaluation.feasible,
                        "evaluations": result.evaluations, "runtime_seconds": result.runtime_seconds,
                    })

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    with (destination / "exact_validation_runs.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(run_rows[0]))
        writer.writeheader()
        writer.writerows(run_rows)

    summary_rows: list[dict[str, Any]] = []
    algorithms = ("list_scheduling", "heft", "genetic_algorithm", "tabu_search")
    contexts: list[int | None] = [None, *budgets]
    for algorithm in algorithms:
        for budget in contexts:
            subset = [
                row for row in run_rows
                if row["algorithm"] == algorithm and row["budget_evaluations"] == budget
            ]
            if not subset:
                continue
            gaps = [float(row["optimality_gap_pct"]) for row in subset]
            by_instance: dict[str, list[float]] = {}
            for row in subset:
                by_instance.setdefault(row["instance_id"], []).append(float(row["optimality_gap_pct"]))
            summary_rows.append({
                "algorithm": algorithm,
                "budget_evaluations": budget,
                "n_runs": len(subset),
                "n_exact_instances": len(by_instance),
                "mean_optimality_gap_pct": sum(gaps) / len(gaps),
                "median_optimality_gap_pct": sorted(gaps)[len(gaps) // 2],
                "mean_instance_median_gap_pct": sum(sorted(values)[len(values) // 2] for values in by_instance.values()) / len(by_instance),
                "exact_solution_hit_rate_pct": sum(value <= 1e-9 for value in gaps) / len(gaps) * 100.0,
                "all_feasible": all(bool(row["feasible"]) for row in subset),
            })
    with (destination / "exact_validation_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)

    metadata = {
        "track": "B", "validation": "m9-exact-six-task-validation-v1",
        "suite_id": manifest["suite_id"], "manifest_sha256": manifest_hash,
        "reference_file_sha256": reference_hash,
        "n_exact_references": len(reference_payload["references"]),
        "algorithms": list(algorithms), "budgets": list(budgets), "runs_per_stochastic_algorithm_budget": runs,
        "n_records": len(run_rows), "n_infeasible": sum(not row["feasible"] for row in run_rows),
        "elapsed_seconds": perf_counter() - started_all,
        "platform": platform.platform(),
    }
    (destination / "validation_metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return metadata
