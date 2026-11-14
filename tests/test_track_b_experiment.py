import json

from hwswbench.track_b.analysis import analyze_track_b_results
from hwswbench.track_b.experiment import run_track_b_experiments
from hwswbench.track_b.reference_cli import build_track_b_exact_references
from hwswbench.track_b.synthetic import build_track_b_suite


def test_track_b_smoke_runner_and_cluster_analysis(tmp_path):
    suite_root = tmp_path / "suite"
    build_track_b_suite(
        suite_root,
        master_seed=123,
        sizes=(6,),
        replicates=1,
        families=("chain", "fork_join", "layered", "sparse_random"),
    )
    reference_path = tmp_path / "references.json"
    references = build_track_b_exact_references(
        suite_root, reference_path, max_tasks=6, max_schedules=100_000
    )
    assert references["n_references"] == 16

    results_dir = tmp_path / "results"
    metadata = run_track_b_experiments(
        suite_root,
        results_dir,
        algorithms=("list_scheduling", "heft", "genetic_algorithm", "tabu_search"),
        budgets=(10, 20),
        runs=3,
        base_seed=7,
        task_sizes=(6,),
        reference_file=reference_path,
        ga_population_size=6,
    )
    assert metadata["n_instances"] == 16
    assert metadata["n_records"] == 224
    assert metadata["records_by_algorithm"] == {
        "list_scheduling": 16,
        "heft": 16,
        "genetic_algorithm": 96,
        "tabu_search": 96,
    }

    raw_rows = [json.loads(line) for line in (results_dir / "run_results.jsonl").read_text().splitlines()]
    assert len(raw_rows) == 224
    assert all(row["feasible"] for row in raw_rows)
    assert all(row["optimality_gap_pct"] >= -1e-8 for row in raw_rows)

    analysis = analyze_track_b_results(results_dir, tmp_path / "analysis", bootstrap_draws=200)
    assert analysis["n_records"] == 224
    assert analysis["n_instances"] == 16
    assert analysis["validation"]["n_duplicate_keys"] == 0
    assert (tmp_path / "analysis" / "cluster_aware_friedman_tests.csv").exists()
    assert (tmp_path / "analysis" / "exact_reference_gap_summary.csv").exists()


def test_track_b_smoke_runner_can_select_constructive_baselines_only(tmp_path):
    suite_root = tmp_path / "suite"
    build_track_b_suite(
        suite_root, master_seed=9, sizes=(6,), replicates=1, families=("chain",)
    )
    results_dir = tmp_path / "results"
    metadata = run_track_b_experiments(
        suite_root,
        results_dir,
        algorithms=("list_scheduling", "heft"),
        budgets=(10,),
        runs=1,
    )
    assert metadata["n_records"] == 8


def test_m9_exact_reference_validation(tmp_path):
    from hwswbench.track_b.validation import validate_track_b_exact_references

    suite_root = tmp_path / "suite"
    build_track_b_suite(
        suite_root, master_seed=44, sizes=(6,), replicates=1, families=("chain",)
    )
    refs = build_track_b_exact_references(
        suite_root, tmp_path / "refs.json", max_tasks=6, max_schedules=100_000
    )
    assert refs["n_references"] == 4
    result = validate_track_b_exact_references(
        suite_root, tmp_path / "refs.json", tmp_path / "validation",
        budgets=(8, 12), runs=2, ga_population_size=5,
    )
    assert result["n_exact_references"] == 4
    assert result["n_infeasible"] == 0
    assert result["n_records"] == 4 * (2 + 2 * 2 * 2)


def test_cluster_friedman_handles_all_ties_without_nan():
    import numpy as np

    from hwswbench.track_b.analysis import _cluster_friedman

    statistic, p_value, kendall_w = _cluster_friedman(
        [np.ones(5), np.ones(5), np.ones(5), np.ones(5)]
    )
    assert statistic == 0.0
    assert p_value == 1.0
    assert kendall_w == 0.0


def test_cluster_friedman_detects_consistent_ordering():
    import numpy as np

    from hwswbench.track_b.analysis import _cluster_friedman

    statistic, p_value, kendall_w = _cluster_friedman(
        [np.ones(8), np.full(8, 2.0), np.full(8, 3.0), np.full(8, 4.0)]
    )
    assert statistic > 0
    assert p_value < 0.01
    assert kendall_w > 0.9
