import json

import pytest

from hwswbench.experiment import run_experiment
from hwswbench.merge import MergeError, merge_run_archives

from test_experiment import _build_tiny_suite


def test_merge_run_archives_combines_disjoint_algorithms(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    shared = {
        "suite_root": suite_root,
        "budgets": (17,),
        "n_runs": 2,
        "base_seed": 9876,
        "reference_path": reference_path,
    }
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    run_experiment(
        output_dir=first_dir,
        algorithms=("tabu_search",),
        **shared,
    )
    run_experiment(
        output_dir=second_dir,
        algorithms=("fm_partitioning", "iterated_hill_climbing"),
        **shared,
    )

    output = tmp_path / "combined" / "run_results.jsonl"
    result = merge_run_archives(
        [first_dir / "run_results.jsonl", second_dir / "run_results.jsonl"],
        output,
    )
    assert result["n_run_records"] == 5
    assert set(result["algorithms"]) == {
        "tabu_search",
        "fm_partitioning",
        "iterated_hill_climbing",
    }
    assert len(output.read_text(encoding="utf-8").splitlines()) == 5
    metadata = json.loads((output.parent / "merge_metadata.json").read_text(encoding="utf-8"))
    assert metadata["n_instances"] == 1


def test_merge_rejects_incompatible_budgets(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    run_experiment(
        suite_root=suite_root,
        output_dir=first_dir,
        algorithms=("tabu_search",),
        budgets=(17,),
        n_runs=2,
        base_seed=9876,
        reference_path=reference_path,
    )
    run_experiment(
        suite_root=suite_root,
        output_dir=second_dir,
        algorithms=("fm_partitioning",),
        budgets=(19,),
        n_runs=2,
        base_seed=9876,
        reference_path=reference_path,
    )
    with pytest.raises(MergeError, match="budgets_objective_evaluations"):
        merge_run_archives(
            [first_dir / "run_results.jsonl", second_dir / "run_results.jsonl"],
            tmp_path / "combined.jsonl",
        )


def test_merge_rejects_overlapping_algorithm_sets(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    shared = {
        "suite_root": suite_root,
        "algorithms": ("tabu_search",),
        "budgets": (17,),
        "n_runs": 2,
        "base_seed": 9876,
        "reference_path": reference_path,
    }
    run_experiment(output_dir=first_dir, **shared)
    run_experiment(output_dir=second_dir, **shared)
    with pytest.raises(MergeError, match="duplicate run record"):
        merge_run_archives(
            [first_dir / "run_results.jsonl", second_dir / "run_results.jsonl"],
            tmp_path / "combined.jsonl",
        )


def test_merge_can_append_diversified_tabu_search_without_replacing_m6_baseline(tmp_path):
    suite_root, reference_path, _ = _build_tiny_suite(tmp_path)
    shared = {
        "suite_root": suite_root,
        "budgets": (17,),
        "n_runs": 2,
        "base_seed": 9876,
        "reference_path": reference_path,
    }
    old_dir = tmp_path / "old_tabu"
    other_dir = tmp_path / "other_m6"
    new_dir = tmp_path / "diversified_tabu"
    run_experiment(output_dir=old_dir, algorithms=("tabu_search",), **shared)
    run_experiment(
        output_dir=other_dir,
        algorithms=("fm_partitioning", "iterated_hill_climbing"), **shared,
    )
    run_experiment(
        output_dir=new_dir,
        algorithms=("tabu_search_diversified",), **shared,
    )
    output = tmp_path / "combined" / "run_results.jsonl"
    result = merge_run_archives(
        [old_dir / "run_results.jsonl", other_dir / "run_results.jsonl", new_dir / "run_results.jsonl"],
        output,
    )
    assert result["n_run_records"] == 7
    assert set(result["algorithms"]) == {
        "tabu_search", "tabu_search_diversified", "fm_partitioning", "iterated_hill_climbing",
    }
