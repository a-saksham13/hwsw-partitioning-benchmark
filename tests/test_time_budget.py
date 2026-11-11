import hashlib
import json
from pathlib import Path

from hwswbench.algorithms import exact_enumeration
from hwswbench.experiment import run_experiment
from hwswbench.io import save_problem_json
from hwswbench.merge import merge_run_archives
from hwswbench.suite import generate_benchmark_instance
from hwswbench.time_analysis import analyze_time_experiment


def _build_time_suite(tmp_path: Path) -> tuple[Path, Path]:
    suite_root = tmp_path / "time_suite"
    instance_dir = suite_root / "instances"
    instance_dir.mkdir(parents=True)
    problem, generation_metadata = generate_benchmark_instance(
        n_tasks=8,
        graph_family="chain",
        communication_profile="balanced",
        area_profile="moderate",
        seed=2026,
        name="time_chain_8",
    )
    instance_path = instance_dir / "time_chain_8.json"
    save_problem_json(problem, instance_path, metadata=generation_metadata)
    digest = hashlib.sha256(instance_path.read_bytes()).hexdigest()
    entry = {
        "instance_id": "time_chain_8",
        "path": "instances/time_chain_8.json",
        "sha256": digest,
        "n_tasks": 8,
        "n_edges": len(problem.edges),
        "graph_family": "chain",
        "communication_profile": "balanced",
        "area_profile": "moderate",
        "replicate": 0,
        "seed": 2026,
    }
    manifest = {
        "suite_id": "time-test-suite",
        "suite_version": "test-v1",
        "model_version": "track-a-v0.1",
        "design": {"n_instances": 1},
        "instances": [entry],
    }
    (suite_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    exact = exact_enumeration(problem)
    reference_path = tmp_path / "time_references.json"
    reference_path.write_text(json.dumps({
        "suite_id": "time-test-suite",
        "model_version": "track-a-v0.1",
        "references": [{
            "instance_id": "time_chain_8",
            "instance_sha256": digest,
            "objective": exact.evaluation.objective,
            "optimality_proven": True,
        }],
    }), encoding="utf-8")
    return suite_root, reference_path


def test_cpu_time_budget_stops_at_evaluation_boundary_and_keeps_incumbent(tmp_path):
    suite_root, reference_path = _build_time_suite(tmp_path)
    output = tmp_path / "time_run"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("random_search", "greedy_improvement"),
        budgets=None,
        budget_mode="cpu_time",
        time_budgets_seconds=(1e-9,),
        max_evaluations_safety_cap=100,
        n_runs=2,
        deterministic_timing_repeats=2,
        base_seed=7,
        reference_path=reference_path,
    )
    assert result["n_run_records"] == 4
    rows = [json.loads(line) for line in (output / "run_results.jsonl").read_text().splitlines()]
    assert len(rows) == 4
    assert all(row["record_schema_version"] == 3 for row in rows)
    assert all(row["budget_mode"] == "cpu_time" for row in rows)
    assert all(row["status"] == "success" and row["feasible"] for row in rows)
    assert all(row["evaluations_used"] == 1 for row in rows)
    assert all(row["stop_reason"] == "cpu_time_deadline" for row in rows)
    assert all(row["cpu_time_seconds"] >= row["cpu_time_budget_seconds"] for row in rows)
    assert all(row["cpu_time_overshoot_seconds"] >= 0 for row in rows)
    assert all(len(row["convergence_timing"]) == 1 for row in rows)
    assert all(row["time_to_optimum_cpu_seconds"] is not None for row in rows if row["reached_proven_optimum"])


def test_time_budget_repeats_deterministic_algorithms_for_timing(tmp_path):
    suite_root, reference_path = _build_time_suite(tmp_path)
    output = tmp_path / "deterministic_timing"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("fm_partitioning",),
        budgets=None,
        budget_mode="cpu_time",
        time_budgets_seconds=(0.1,),
        max_evaluations_safety_cap=100,
        n_runs=3,
        deterministic_timing_repeats=3,
        reference_path=reference_path,
    )
    assert result["n_run_records"] == 3
    rows = [json.loads(line) for line in (output / "run_results.jsonl").read_text().splitlines()]
    assert [row["run_index"] for row in rows] == [0, 1, 2]
    assert all(row["algorithm_kind"] == "deterministic" for row in rows)


def test_cpu_time_archives_merge_and_time_analysis_runs(tmp_path):
    suite_root, reference_path = _build_time_suite(tmp_path)
    shared = {
        "suite_root": suite_root,
        "budgets": None,
        "budget_mode": "cpu_time",
        "time_budgets_seconds": (1e-9,),
        "max_evaluations_safety_cap": 100,
        "n_runs": 2,
        "deterministic_timing_repeats": 2,
        "base_seed": 77,
        "reference_path": reference_path,
    }
    random_dir = tmp_path / "random"
    greedy_dir = tmp_path / "greedy"
    run_experiment(output_dir=random_dir, algorithms=("random_search",), **shared)
    run_experiment(output_dir=greedy_dir, algorithms=("greedy_improvement",), **shared)
    merged = tmp_path / "merged" / "run_results.jsonl"
    merged.parent.mkdir()
    result = merge_run_archives(
        [random_dir / "run_results.jsonl", greedy_dir / "run_results.jsonl"], merged
    )
    assert result["n_run_records"] == 4
    analysis = analyze_time_experiment(merged, tmp_path / "time_analysis")
    assert analysis["n_records"] == 4
    assert (tmp_path / "time_analysis" / "summary_by_time_budget.csv").is_file()
    assert (tmp_path / "time_analysis" / "time_to_target_summary.csv").is_file()


def test_time_analysis_retains_failed_runs_and_counts_target_misses(tmp_path):
    suite_root, reference_path = _build_time_suite(tmp_path)
    output = tmp_path / "mixed_success_failure"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("random_search", "simulated_annealing"),
        budgets=None,
        budget_mode="cpu_time",
        time_budgets_seconds=(0.1,),
        max_evaluations_safety_cap=100,
        n_runs=2,
        base_seed=91,
        reference_path=reference_path,
        algorithm_params={"simulated_annealing": {"initial_temperature": -1.0}},
    )
    assert result["n_run_records"] == 4
    rows = [json.loads(line) for line in (output / "run_results.jsonl").read_text().splitlines()]
    failed = [row for row in rows if row["algorithm"] == "simulated_annealing"]
    assert len(failed) == 2
    assert all(row["status"] == "failed" for row in failed)
    assert all(row["reference_objective"] is not None for row in failed)
    assert all(row["runtime_seconds"] is not None for row in failed)

    analysis_dir = tmp_path / "mixed_success_analysis"
    analyze_time_experiment(output / "run_results.jsonl", analysis_dir)
    import csv

    with (analysis_dir / "summary_by_time_budget.csv").open(newline="", encoding="utf-8") as handle:
        summary = list(csv.DictReader(handle))
    sa_summary = next(row for row in summary if row["algorithm"] == "simulated_annealing")
    assert sa_summary["n_instances_with_success"] == "0"
    assert sa_summary["n_instances_without_success"] == "1"
    assert sa_summary["objective_mean_across_instance_medians"] == ""

    with (analysis_dir / "time_to_target_summary.csv").open(newline="", encoding="utf-8") as handle:
        targets = list(csv.DictReader(handle))
    sa_optimum = next(
        row for row in targets
        if row["algorithm"] == "simulated_annealing" and row["target"] == "proven_optimum"
    )
    assert sa_optimum["n_exact_reference_instances"] == "1"
    assert sa_optimum["instance_target_hit_rate_mean"] == "0.0"


def _build_two_instance_suite(tmp_path: Path) -> tuple[Path, str]:
    import shutil

    suite_root, _ = _build_time_suite(tmp_path)
    manifest_path = suite_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    first_entry = dict(manifest["instances"][0])
    second_entry = dict(first_entry)
    second_entry["instance_id"] = "time_chain_8_alt"
    second_entry["path"] = "instances/time_chain_8_alt.json"
    shutil.copyfile(
        suite_root / first_entry["path"], suite_root / second_entry["path"]
    )
    manifest["instances"].append(second_entry)
    manifest["design"]["n_instances"] = 2
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    exclusion_file = tmp_path / "exclude.txt"
    exclusion_file.write_text(first_entry["instance_id"] + "\n", encoding="utf-8")
    return suite_root, str(exclusion_file)


def test_wall_time_mode_uses_perf_counter_and_separate_repetition_counts(tmp_path):
    suite_root, reference_path = _build_time_suite(tmp_path)
    output = tmp_path / "wall_time_run"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("random_search", "fm_partitioning"),
        budgets=None,
        budget_mode="wall_time",
        time_budgets_seconds=(1e-9,),
        max_evaluations_safety_cap=100,
        n_runs=3,
        # In wall_time mode the default deterministic timing count is five.
        base_seed=101,
        reference_path=reference_path,
    )
    assert result["n_run_records"] == 8
    rows = [json.loads(line) for line in (output / "run_results.jsonl").read_text().splitlines()]
    assert len(rows) == 8
    stochastic_rows = [row for row in rows if row["algorithm"] == "random_search"]
    deterministic_rows = [row for row in rows if row["algorithm"] == "fm_partitioning"]
    assert len(stochastic_rows) == 3
    assert len(deterministic_rows) == 5
    assert all(row["record_schema_version"] == 3 for row in rows)
    assert all(row["budget_mode"] == "wall_time" for row in rows)
    assert all(row["primary_time_clock"] == "perf_counter_ns" for row in rows)
    assert all(row["status"] == "success" and row["feasible"] for row in rows)
    assert all(row["wall_time_budget_seconds"] == 1e-9 for row in rows)
    assert all(row["cpu_time_budget_seconds"] is None for row in rows)
    assert all(row["wall_time_seconds"] == row["runtime_seconds"] for row in rows)
    assert all(row["primary_time_seconds"] >= 1e-9 for row in rows)
    assert all(row["wall_time_overshoot_seconds"] >= 0 for row in rows)
    assert all(row["cpu_time_seconds"] is not None for row in rows)

    analysis_result = analyze_time_experiment(
        output / "run_results.jsonl", tmp_path / "wall_analysis"
    )
    assert analysis_result["n_records"] == 8
    import csv
    with (tmp_path / "wall_analysis" / "summary_by_time_budget.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        summary = list(csv.DictReader(handle))
    assert summary
    assert {row["budget_mode"] for row in summary} == {"wall_time"}
    assert all(row["budget_wall_seconds"] == "1e-09" for row in summary)


def test_pre_run_exclusions_are_applied_before_execution_and_analysis(tmp_path):
    suite_root, exclusion_file = _build_two_instance_suite(tmp_path)
    output = tmp_path / "preexcluded_run"
    result = run_experiment(
        suite_root=suite_root,
        output_dir=output,
        algorithms=("random_search", "fm_partitioning"),
        budgets=None,
        budget_mode="wall_time",
        time_budgets_seconds=(1e-9,),
        max_evaluations_safety_cap=100,
        n_runs=2,
        deterministic_timing_repeats=1,
        exclude_instance_ids_file=exclusion_file,
    )
    assert result["n_instances"] == 1
    assert result["n_run_records"] == 3
    metadata = json.loads((output / "experiment_metadata.json").read_text())
    assert metadata["config"]["n_excluded_instances"] == 1
    assert metadata["config"]["excluded_instance_ids"] == ["time_chain_8"]
    assert metadata["config"]["n_selected_instances"] == 1
    rows = [json.loads(line) for line in (output / "run_results.jsonl").read_text().splitlines()]
    assert {row["instance_id"] for row in rows} == {"time_chain_8_alt"}

    analysis_dir = tmp_path / "preexcluded_analysis"
    analysis_result = analyze_time_experiment(
        output / "run_results.jsonl",
        analysis_dir,
        exclude_instance_ids_file=exclusion_file,
    )
    assert analysis_result["n_records"] == 3
    report = (analysis_dir / "README.md").read_text(encoding="utf-8")
    assert "1 excluded before execution" in report


def test_cpu_and_wall_time_archives_cannot_be_merged(tmp_path):
    suite_root, reference_path = _build_time_suite(tmp_path)
    shared = {
        "suite_root": suite_root,
        "budgets": None,
        "time_budgets_seconds": (1e-9,),
        "max_evaluations_safety_cap": 100,
        "n_runs": 1,
        "deterministic_timing_repeats": 1,
        "reference_path": reference_path,
    }
    cpu_dir = tmp_path / "cpu"
    wall_dir = tmp_path / "wall"
    run_experiment(
        output_dir=cpu_dir, algorithms=("random_search",), budget_mode="cpu_time", **shared
    )
    run_experiment(
        output_dir=wall_dir, algorithms=("fm_partitioning",), budget_mode="wall_time", **shared
    )
    from hwswbench.merge import MergeError
    import pytest
    with pytest.raises(MergeError, match="not compatible"):
        merge_run_archives(
            [cpu_dir / "run_results.jsonl", wall_dir / "run_results.jsonl"],
            tmp_path / "mixed_mode.jsonl",
        )
