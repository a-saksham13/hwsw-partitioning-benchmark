"""Reproducible experiment runner for Track B M9."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
from typing import Any, Iterable

from .algorithms import genetic_algorithm, heft_scheduling, list_scheduling, tabu_search
from .evaluate import evaluate_schedule
from .io import load_track_b_problem_json, schedule_to_dict

ALGORITHMS = ("list_scheduling", "heft", "genetic_algorithm", "tabu_search")
STOCHASTIC_ALGORITHMS = ("genetic_algorithm", "tabu_search")
DEFAULT_BUDGETS = (100, 500, 2000)
DEFAULT_RUNS = 30


def _stable_seed(base_seed: int, *parts: object) -> int:
    token = "|".join((str(base_seed), *(str(part) for part in parts)))
    return int.from_bytes(sha256(token.encode("utf-8")).digest()[:8], "big") % (2**32)


def _load_references(path: str | Path | None) -> tuple[dict[str, dict[str, Any]], str | None]:
    if path is None:
        return {}, None
    source = Path(path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    if payload.get("track") != "B" or payload.get("reference_schema_version") != 1:
        raise ValueError("reference file is not compatible with Track B reference schema v1")
    references = {item["instance_id"]: item for item in payload.get("references", [])}
    return references, sha256(source.read_bytes()).hexdigest()


def _build_record(
    *,
    suite_id: str,
    manifest_sha256: str,
    instance: dict[str, Any],
    algorithm_result: Any,
    budget: int | None,
    run_index: int,
    exact_reference: dict[str, Any] | None,
) -> dict[str, Any]:
    gap = None
    exact_value = None
    if exact_reference is not None:
        exact_value = float(exact_reference["makespan"])
        gap = (algorithm_result.makespan - exact_value) / exact_value * 100.0
        if gap < -1e-7:
            raise RuntimeError(
                f"algorithm {algorithm_result.algorithm} beat exact reference for "
                f"{instance['instance_id']}: gap={gap}"
            )
        gap = max(0.0, gap)

    return {
        "track": "B",
        "track_b_model_version": "track-b-v1.0",
        "suite_id": suite_id,
        "manifest_sha256": manifest_sha256,
        "instance_id": instance["instance_id"],
        "instance_sha256": instance["sha256"],
        "skeleton_id": instance["skeleton_id"],
        "replicate": instance["replicate"],
        "graph_family": instance["graph_family"],
        "n_tasks": instance["n_tasks"],
        "n_edges": instance["n_edges"],
        "communication_profile": instance["communication_profile"],
        "area_profile": instance["area_profile"],
        "algorithm": algorithm_result.algorithm,
        "algorithm_class": "constructive" if budget is None else "metaheuristic",
        "budget_evaluations": budget,
        "budget_label": "one_pass" if budget is None else str(budget),
        "run_index": run_index,
        "seed": algorithm_result.seed,
        "feasible": True,
        "makespan": algorithm_result.makespan,
        "evaluations": algorithm_result.evaluations,
        "runtime_seconds": algorithm_result.runtime_seconds,
        "exact_makespan": exact_value,
        "optimality_gap_pct": gap,
        "details": algorithm_result.details,
        "schedule": schedule_to_dict(algorithm_result.schedule),
    }


def run_track_b_experiments(
    suite_root: str | Path,
    output_dir: str | Path,
    *,
    algorithms: Iterable[str] = ALGORITHMS,
    budgets: tuple[int, ...] = DEFAULT_BUDGETS,
    runs: int = DEFAULT_RUNS,
    base_seed: int = 20261113,
    task_sizes: tuple[int, ...] | None = None,
    graph_families: tuple[str, ...] | None = None,
    reference_file: str | Path | None = None,
    limit_instances: int | None = None,
    ga_population_size: int = 30,
) -> dict[str, Any]:
    selected_algorithms = tuple(dict.fromkeys(algorithms))
    if not selected_algorithms or any(name not in ALGORITHMS for name in selected_algorithms):
        raise ValueError(f"algorithms must be selected from {ALGORITHMS}")
    if runs < 1:
        raise ValueError("runs must be at least 1")
    if not budgets or any(value < 1 for value in budgets) or len(set(budgets)) != len(budgets):
        raise ValueError("budgets must be unique positive integers")
    if limit_instances is not None and limit_instances < 1:
        raise ValueError("limit_instances must be positive")

    root = Path(suite_root)
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("model_version") != "track-b-v1.0":
        raise ValueError("Track B suite model version is incompatible")
    manifest_hash = sha256(manifest_path.read_bytes()).hexdigest()
    reference_map, reference_hash = _load_references(reference_file)

    instances = list(manifest["instances"])
    if task_sizes is not None:
        wanted_sizes = set(task_sizes)
        instances = [item for item in instances if item["n_tasks"] in wanted_sizes]
    if graph_families is not None:
        wanted_families = set(graph_families)
        instances = [item for item in instances if item["graph_family"] in wanted_families]
    if limit_instances is not None:
        instances = instances[:limit_instances]
    if not instances:
        raise ValueError("no Track B instances selected")

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    results_path = destination / "run_results.jsonl"
    count = 0
    by_algorithm: dict[str, int] = {name: 0 for name in selected_algorithms}
    started_all = perf_counter()

    metadata = {
        "track": "B",
        "protocol": "m9-track-b-evaluation-budget-v1",
        "status": "running",
        "suite_id": manifest["suite_id"],
        "manifest_sha256": manifest_hash,
        "reference_file_sha256": reference_hash,
        "selected_instances": [item["instance_id"] for item in instances],
        "selected_task_sizes": sorted({item["n_tasks"] for item in instances}),
        "selected_graph_families": sorted({item["graph_family"] for item in instances}),
        "algorithms": list(selected_algorithms),
        "budgets_evaluations": list(budgets),
        "stochastic_runs_per_instance_budget": runs,
        "deterministic_baseline_policy": "one pass per instance; budget-independent",
        "paired_seed_policy": "stable seed derived from base_seed, instance_id, and run_index; shared across GA, Tabu, and budgets",
        "ga_population_size": ga_population_size,
        "base_seed": base_seed,
        "n_instances": len(instances),
        "n_records": 0,
        "processed_instances": 0,
        "records_by_algorithm": by_algorithm,
        "python_version": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
    }
    metadata_path = destination / "experiment_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")

    with results_path.open("w", encoding="utf-8", newline="\n") as handle:
        for index, item in enumerate(instances, start=1):
            instance_path = root / item["path"]
            digest = sha256(instance_path.read_bytes()).hexdigest()
            if digest != item["sha256"]:
                raise ValueError(f"SHA-256 mismatch for Track B instance {item['instance_id']}")
            problem, _ = load_track_b_problem_json(instance_path)
            exact_reference = reference_map.get(item["instance_id"])
            if exact_reference is not None and exact_reference.get("instance_sha256") != digest:
                raise ValueError(f"exact-reference hash mismatch for {item['instance_id']}")

            # Constructive baselines are one-pass algorithms. Their single
            # schedule is reused as a budget-independent reference in analysis.
            for algorithm in selected_algorithms:
                if algorithm == "list_scheduling":
                    result = list_scheduling(problem)
                    record = _build_record(
                        suite_id=manifest["suite_id"], manifest_sha256=manifest_hash,
                        instance=item, algorithm_result=result, budget=None,
                        run_index=0, exact_reference=exact_reference,
                    )
                    handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
                    count += 1
                    by_algorithm[algorithm] += 1
                elif algorithm == "heft":
                    result = heft_scheduling(problem)
                    record = _build_record(
                        suite_id=manifest["suite_id"], manifest_sha256=manifest_hash,
                        instance=item, algorithm_result=result, budget=None,
                        run_index=0, exact_reference=exact_reference,
                    )
                    handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
                    count += 1
                    by_algorithm[algorithm] += 1

            for algorithm in selected_algorithms:
                if algorithm not in STOCHASTIC_ALGORITHMS:
                    continue
                for budget in budgets:
                    for run_index in range(runs):
                        seed = _stable_seed(base_seed, item["instance_id"], run_index)
                        if algorithm == "genetic_algorithm":
                            result = genetic_algorithm(
                                problem, seed=seed, evaluation_budget=budget,
                                population_size=ga_population_size,
                            )
                        else:
                            result = tabu_search(
                                problem, seed=seed, evaluation_budget=budget,
                            )
                        record = _build_record(
                            suite_id=manifest["suite_id"], manifest_sha256=manifest_hash,
                            instance=item, algorithm_result=result, budget=budget,
                            run_index=run_index, exact_reference=exact_reference,
                        )
                        handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
                        count += 1
                        by_algorithm[algorithm] += 1
            if index % 10 == 0 or index == len(instances):
                handle.flush()
                metadata["status"] = "running"
                metadata["processed_instances"] = index
                metadata["n_records"] = count
                metadata["records_by_algorithm"] = dict(by_algorithm)
                metadata["elapsed_so_far_seconds"] = perf_counter() - started_all
                metadata_path.write_text(
                    json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8",
                )
                print(f"Track B M9: {index}/{len(instances)} instances; {count} records written")

    metadata["status"] = "completed"
    metadata["processed_instances"] = len(instances)
    metadata["n_records"] = count
    metadata["records_by_algorithm"] = dict(by_algorithm)
    metadata["elapsed_experiment_seconds"] = perf_counter() - started_all
    metadata_path.write_text(
        json.dumps(metadata, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return metadata
