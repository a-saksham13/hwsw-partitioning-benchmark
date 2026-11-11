import csv
import hashlib
import json
from pathlib import Path

import pytest

from hwswbench.algorithms import exact_enumeration
from hwswbench.analysis import load_run_records, summarize_results
from hwswbench.experiment import ExperimentError, run_experiment
from hwswbench.io import save_problem_json
from hwswbench.suite import generate_benchmark_instance


def _build_tiny_suite(tmp_path: Path) -> tuple[Path, Path, str]:
    suite_root = tmp_path / "tiny_suite"
    instance_dir = suite_root / "instances"
    instance_dir.mkdir(parents=True)

    problem, generation_metadata = generate_benchmark_instance(
        n_tasks=8,
        graph_family="chain",
        communication_profile="balanced",
        area_profile="moderate",
        seed=456,
        name="tiny_chain_8",
    )
    instance_path = instance_dir / "tiny_chain_8.json"
    save_problem_json(problem, instance_path, metadata=generation_metadata)
    digest = hashlib.sha256(instance_path.read_bytes()).hexdigest()
    instance_id = "tiny_chain_8"
    entry = {
        "instance_id": instance_id,
        "path": "instances/tiny_chain_8.json",
        "sha256": digest,
        "n_tasks": problem.n_tasks,
        "n_edges": len(problem.edges),
        "graph_family": "chain",
        "communication_profile": "balanced",
        "area_profile": "moderate",
        "replicate": 0,
        "seed": 456,
    }
    manifest = {
        "suite_id": "tiny-test-suite",
        "suite_version": "test-v1",
        "model_version": "track-a-v0.1",
        "design": {"n_instances": 1},
        "instances": [entry],
    }
    (suite_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    exact = exact_enumeration(problem)
    references = {
        "suite_id": "tiny-test-suite",
        "model_version": "track-a-v0.1",
        "references": [
            {
                "instance_id": instance_id,
                "instance_sha256": digest,
                "objective": exact.evaluation.objective,
                "optimality_proven": True,
            }
        ],
    }
    reference_path = tmp_path / "references.json"
    reference_path.write_text(json.dumps(references, indent=2), encoding="utf-8")
    return suite_root, reference_path, instance_id


def _compact_records(path: Path) -> list[tuple]:
    records = load_run_records(path)
    return sorted(
        (
            record["instance_id"],
            record["algorithm"],
            record["budget"],
            record["run_index"],
            record["seed"],
            record["objective"],
            record["assignment_bits"],
            record["evaluations_used"],
            record["optimality_gap_percent"],
            record["convergence"],
        )
        for record in records
    )


def test_runner_writes_raw_results_summaries_and_references(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    output = tmp_path / "experiment"

    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("random_search", "greedy_improvement"),
        budgets=(20, 40),
        n_runs=3,
        base_seed=99,
        reference_path=reference_path,
        max_convergence_points=7,
    )

    assert result["status"] == "completed"
    assert result["n_instances"] == 1
    assert result["n_run_records"] == 8  # 3 stochastic runs + 1 deterministic run, x 2 budgets
    assert result["n_failed_runs"] == 0

    expected_files = {
        "experiment_metadata.json",
        "run_results.jsonl",
        "run_results.csv",
        "convergence.jsonl",
        "summary_by_instance.csv",
        "summary_by_category.csv",
    }
    assert expected_files.issubset({path.name for path in output.iterdir()})

    records = load_run_records(output / "run_results.jsonl")
    assert len(records) == 8
    assert all(record["status"] == "success" for record in records)
    assert all(record["optimality_gap_percent"] >= -1e-10 for record in records)
    assert all(record["feasible"] for record in records)
    assert all(len(record["convergence"]) <= 7 for record in records)

    stochastic = [record for record in records if record["algorithm"] == "random_search"]
    greedy = [record for record in records if record["algorithm"] == "greedy_improvement"]
    assert len(stochastic) == 6
    assert len(greedy) == 2
    assert all(record["evaluations_used"] == record["budget"] for record in stochastic)
    assert all(record["evaluations_used"] <= record["budget"] for record in greedy)
    assert all(record["seed"] is not None for record in stochastic)
    assert all(record["seed"] is None for record in greedy)

    with (output / "summary_by_instance.csv").open(encoding="utf-8", newline="") as file:
        summaries = list(csv.DictReader(file))
    assert len(summaries) == 4
    random_summary = next(row for row in summaries if row["algorithm"] == "random_search")
    assert int(random_summary["n_runs"]) == 3
    assert int(random_summary["n_successful"]) == 3
    assert float(random_summary["run_success_rate"]) == pytest.approx(1.0)
    assert 0.0 <= float(random_summary["candidate_feasibility_rate_pooled"]) <= 1.0
    greedy_summary = next(row for row in summaries if row["algorithm"] == "greedy_improvement")
    assert greedy_summary["objective_std"] == ""  # sample SD is undefined for one run
    greedy_summary = next(row for row in summaries if row["algorithm"] == "greedy_improvement")
    assert greedy_summary["objective_std"] == ""  # sample SD is undefined for one run


def test_runner_reproducibility_excludes_machine_dependent_runtime(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    kwargs = {
        "suite_root": suite_root,
        "algorithms": ("random_search", "simulated_annealing", "greedy_improvement"),
        "budgets": (31,),
        "n_runs": 3,
        "base_seed": 123456,
        "reference_path": reference_path,
    }
    first = run_experiment(output_dir=tmp_path / "first", **kwargs)
    second = run_experiment(output_dir=tmp_path / "second", **kwargs)
    assert first["n_run_records"] == second["n_run_records"] == 7
    assert _compact_records(tmp_path / "first" / "run_results.jsonl") == _compact_records(
        tmp_path / "second" / "run_results.jsonl"
    )


def test_runner_verifies_instance_hash_before_running(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    instance = suite_root / "instances" / "tiny_chain_8.json"
    instance.write_text(instance.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ExperimentError, match="SHA-256 mismatch"):
        run_experiment(
            suite_root=suite_root,
            output_dir=tmp_path / "bad_hash",
            algorithms=("random_search",),
            budgets=(10,),
            n_runs=1,
            reference_path=reference_path,
        )


def test_runner_rejects_stale_reference_hash(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    reference_payload = json.loads(reference_path.read_text(encoding="utf-8"))
    reference_payload["references"][0]["instance_sha256"] = "0" * 64
    reference_path.write_text(json.dumps(reference_payload), encoding="utf-8")
    with pytest.raises(ExperimentError, match="stale"):
        run_experiment(
            suite_root=suite_root,
            output_dir=tmp_path / "stale_reference",
            algorithms=("random_search",),
            budgets=(10,),
            n_runs=1,
            reference_path=reference_path,
        )


def test_runner_records_algorithm_failures_instead_of_silently_dropping_them(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    output = tmp_path / "failed_runs"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("genetic_algorithm",),
        budgets=(10,),
        n_runs=1,
        reference_path=reference_path,
        algorithm_params={"genetic_algorithm": {"population_size": 1}},
    )
    records = load_run_records(output / "run_results.jsonl")
    assert result["n_failed_runs"] == 1
    assert records[0]["status"] == "failed"
    assert records[0]["error_type"] == "ValueError"


def test_runner_requires_empty_output_directory_unless_overwrite(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    output = tmp_path / "existing"
    output.mkdir()
    (output / "keep.txt").write_text("do not overwrite", encoding="utf-8")
    with pytest.raises(ExperimentError, match="not empty"):
        run_experiment(
            suite_root=suite_root,
            output_dir=output,
            algorithms=("random_search",),
            budgets=(10,),
            n_runs=1,
            reference_path=reference_path,
        )
    assert (output / "keep.txt").read_text(encoding="utf-8") == "do not overwrite"


def test_posthoc_summary_regenerates_csv_files(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    output = tmp_path / "experiment"
    run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("random_search",),
        budgets=(15,),
        n_runs=2,
        reference_path=reference_path,
    )
    (output / "summary_by_instance.csv").unlink()
    result = summarize_results(output / "run_results.jsonl")
    assert result["n_run_records"] == 2
    assert (output / "summary_by_instance.csv").is_file()
    assert (output / "summary_by_category.csv").is_file()


def test_m6_algorithms_are_registered_and_run_through_experiment_runner(tmp_path):
    from hwswbench.experiment import ALGORITHM_FUNCTIONS, DETERMINISTIC_ALGORITHMS

    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    algorithms = ("tabu_search", "fm_partitioning", "iterated_hill_climbing")
    assert all(name in ALGORITHM_FUNCTIONS for name in algorithms)
    assert "fm_partitioning" in DETERMINISTIC_ALGORITHMS

    output = tmp_path / "m6_experiment"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=algorithms,
        budgets=(23,),
        n_runs=2,
        base_seed=1729,
        reference_path=reference_path,
    )
    assert result["status"] == "completed"
    assert result["n_run_records"] == 5  # two stochastic x 2 runs, plus one FM run
    assert result["n_failed_runs"] == 0

    records = load_run_records(output / "run_results.jsonl")
    by_algorithm = {name: [row for row in records if row["algorithm"] == name] for name in algorithms}
    assert len(by_algorithm["tabu_search"]) == 2
    assert len(by_algorithm["iterated_hill_climbing"]) == 2
    assert len(by_algorithm["fm_partitioning"]) == 1
    assert by_algorithm["fm_partitioning"][0]["seed"] is None
    assert all(row["seed"] is not None for name in ("tabu_search", "iterated_hill_climbing") for row in by_algorithm[name])
    assert all(row["status"] == "success" and row["feasible"] for row in records)


def test_diversified_tabu_search_is_registered_and_records_parameters(tmp_path):
    from hwswbench.experiment import ALGORITHM_FUNCTIONS, DEFAULT_ALGORITHM_PARAMS

    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    assert "tabu_search_diversified" in ALGORITHM_FUNCTIONS
    output = tmp_path / "tabu_diversified_experiment"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("tabu_search_diversified",),
        budgets=(25,),
        n_runs=2,
        base_seed=20261110,
        reference_path=reference_path,
    )
    assert result["status"] == "completed"
    records = load_run_records(output / "run_results.jsonl")
    assert len(records) == 2
    assert all(row["status"] == "success" and row["feasible"] for row in records)
    assert all(row["algorithm"] == "tabu_search_diversified" for row in records)
    assert all(row["parameters"] == DEFAULT_ALGORITHM_PARAMS["tabu_search_diversified"] for row in records)
