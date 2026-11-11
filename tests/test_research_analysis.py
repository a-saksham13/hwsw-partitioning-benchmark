from __future__ import annotations

import json
import csv
from pathlib import Path

import pytest

from hwswbench.research_analysis import (
    _cluster_matrix,
    _friedman_permutation_p_value,
    _friedman_row,
    _holm_adjust,
    _paired_test,
    analyze_experiment,
)


def test_friedman_permutation_test_is_seeded_and_detects_clear_ordering():
    algorithms = ("A", "B", "C", "D")
    values = {
        "A": [1.0, 1.1, 0.9, 1.05, 0.95, 1.02, 0.98, 1.03],
        "B": [2.0, 2.1, 1.9, 2.05, 1.95, 2.02, 1.98, 2.03],
        "C": [3.0, 3.1, 2.9, 3.05, 2.95, 3.02, 2.98, 3.03],
        "D": [4.0, 4.1, 3.9, 4.05, 3.95, 4.02, 3.98, 4.03],
    }
    first = _friedman_permutation_p_value(values, algorithms, seed=1234, samples=5000)
    second = _friedman_permutation_p_value(values, algorithms, seed=1234, samples=5000)
    assert first == second
    assert 0.0 < first < 0.05


def test_friedman_row_reports_asymptotic_and_permutation_p_values():
    algorithms = ("A", "B", "C", "D")
    values = {
        "A": [1.0, 1.1, 0.9, 1.05, 0.95, 1.02],
        "B": [2.0, 2.1, 1.9, 2.05, 1.95, 2.02],
        "C": [3.0, 3.1, 2.9, 3.05, 2.95, 3.02],
        "D": [4.0, 4.1, 3.9, 4.05, 3.95, 4.02],
    }
    row = _friedman_row(100, "unit-test", algorithms, [f"c{i}" for i in range(6)], values)
    assert row["p_value"] is not None
    assert row["permutation_p_value"] is not None
    assert row["permutation_samples"] == 50_000
    assert row["permutation_seed"] is not None


def _fake_instance_metrics():
    rows = []
    # Two independent graph skeletons, each with all 3 communication x 3 area
    # variants. The profile variants must collapse to one paired observation.
    for cluster_index in range(2):
        for comm_index in range(3):
            for area_index in range(3):
                instance_id = f"c{cluster_index}-m{comm_index}-a{area_index}"
                for algorithm, ratio, rank in (
                    ("A", 1.0 + 0.01 * cluster_index, 1.0),
                    ("B", 1.1 + 0.01 * area_index, 2.0),
                    ("C", 1.2 + 0.01 * comm_index, 3.0),
                ):
                    rows.append({
                        "budget": 100, "instance_id": instance_id,
                        "cluster_id": f"cluster-{cluster_index}",
                        "graph_family": "chain", "n_tasks": 12,
                        "communication_profile": f"comm-{comm_index}",
                        "area_profile": f"area-{area_index}",
                        "algorithm": algorithm,
                        "relative_ratio_to_best": ratio,
                        "instance_rank": rank,
                    })
    return rows


def test_holm_adjustment_is_monotone_in_sorted_order():
    adjusted = _holm_adjust([0.04, 0.01, 0.03])
    assert adjusted == pytest.approx([0.06, 0.03, 0.06])


def test_paired_test_all_ties_returns_neutral_result():
    p_value, effect = _paired_test([0.0, 0.0, 0.0])
    assert p_value == 1.0
    assert effect == 0.0


def test_cluster_matrix_collapses_nine_profile_variants():
    rows = _fake_instance_metrics()
    clusters, ratios, ranks, _ = _cluster_matrix(rows, 100, ("A", "B", "C"))
    assert clusters == ["cluster-0", "cluster-1"]
    assert ratios["A"] == pytest.approx([1.0, 1.01])
    assert ratios["B"] == pytest.approx([1.11, 1.11])
    assert ratios["C"] == pytest.approx([1.21, 1.21])
    assert ranks["A"] == [1.0, 1.0]


def test_cluster_matrix_drops_incomplete_profile_cluster():
    rows = _fake_instance_metrics()
    rows = [row for row in rows if not (row["cluster_id"] == "cluster-1" and row["instance_id"].endswith("a2"))]
    clusters, *_ = _cluster_matrix(rows, 100, ("A", "B", "C"))
    assert clusters == ["cluster-0"]


def test_analysis_smoke_archive_writes_outputs(tmp_path):
    # Use the small, checked-in development integration archive. Its two selected instances
    # do not form a complete 3x3 profile cluster, so no significance test should
    # be fabricated from them.
    project_root = Path(__file__).resolve().parents[1]
    archive = project_root / "results" / "development_smoke_test" / "run_results.jsonl"
    if not archive.is_file():
        pytest.skip("integration smoke archive is not present in source checkout")
    out = tmp_path / "analysis"
    report = analyze_experiment(archive, out, make_plots=True)
    assert report["n_raw_records"] > 0
    assert report["n_friedman_tests"] == 0
    assert (out / "analysis_report.json").is_file()
    assert (out / "ANALYSIS_NOTES.md").is_file()
    assert (out / "performance_profiles.png").is_file()


def test_analysis_uses_graph_skeletons_as_independent_units(tmp_path):
    from hwswbench.research_analysis import analyze_experiment

    records = []
    algorithms = ["random_search", "simulated_annealing", "genetic_algorithm", "binary_pso", "greedy_improvement"]
    for cluster in range(6):
        for communication in ("compute_dominant", "balanced", "communication_dominant"):
            for area in ("tight", "moderate", "loose"):
                instance_id = f"chain12r{cluster}-{communication}-{area}"
                for rank, algorithm in enumerate(algorithms, start=1):
                    value = 100.0 + rank * 10.0 + cluster * 0.1
                    records.append({
                        "status": "success", "instance_id": instance_id,
                        "algorithm": algorithm, "budget": 100, "run_index": 0,
                        "objective": value, "runtime_seconds": 0.001,
                        "evaluations_used": 100, "feasible_evaluations": 100,
                        "candidate_feasibility_rate": 1.0, "feasible": True,
                        "graph_family": "chain", "n_tasks": 12,
                        "n_edges": 11, "communication_profile": communication,
                        "area_profile": area, "replicate": cluster,
                        "optimality_gap_percent": None,
                        "reached_proven_optimum": None,
                    })
    archive = tmp_path / "run_results.jsonl"
    archive.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
    report = analyze_experiment(archive, tmp_path / "analysis", make_plots=False)
    assert report["n_raw_records"] == len(records)
    assert report["n_independent_graph_clusters_by_group"]["100|overall"] == 6
    assert report["n_friedman_tests"] >= 1
    tests = list(csv.DictReader((tmp_path / "analysis" / "friedman_tests.csv").open(encoding="utf-8")))
    overall = next(row for row in tests if row["group"] == "overall")
    assert int(overall["n_instances"]) == 6
    assert overall["holm_adjusted_p_value"] != ""
    assert all(row["group"] != "n_tasks=12" for row in tests)
    assert overall["permutation_p_value"] != ""
    assert overall["holm_adjusted_permutation_p_value"] != ""


def test_analysis_excludes_declared_instances_before_clustering(tmp_path):
    records = []
    algorithms = ["random_search", "simulated_annealing", "genetic_algorithm", "binary_pso", "greedy_improvement"]
    for cluster in range(6):
        for communication in ("compute_dominant", "balanced", "communication_dominant"):
            for area in ("tight", "moderate", "loose"):
                instance_id = f"chain12r{cluster}-{communication}-{area}"
                for rank, algorithm in enumerate(algorithms, start=1):
                    records.append({
                        "status": "success", "instance_id": instance_id,
                        "algorithm": algorithm, "budget": 100, "run_index": 0,
                        "objective": 100.0 + rank * 10.0 + cluster * 0.1,
                        "runtime_seconds": 0.001, "evaluations_used": 100,
                        "feasible_evaluations": 100, "candidate_feasibility_rate": 1.0,
                        "feasible": True, "graph_family": "chain", "n_tasks": 12,
                        "n_edges": 11, "communication_profile": communication,
                        "area_profile": area, "replicate": cluster,
                        "optimality_gap_percent": None, "reached_proven_optimum": None,
                    })
    archive = tmp_path / "run_results.jsonl"
    archive.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
    exclusions = tmp_path / "exclude.txt"
    exclusions.write_text("# exclude one complete graph-skeleton cluster\n" + "\n".join(
        f"chain12r5-{communication}-{area}"
        for communication in ("compute_dominant", "balanced", "communication_dominant")
        for area in ("tight", "moderate", "loose")
    ) + "\n", encoding="utf-8")
    report = analyze_experiment(
        archive, tmp_path / "analysis_filtered", make_plots=False,
        exclude_instance_ids_file=exclusions,
    )
    assert report["n_input_records"] == len(records)
    assert report["n_excluded_instance_ids"] == 9
    assert report["n_excluded_records"] == 9 * len(algorithms)
    assert report["n_raw_records"] == len(records) - 9 * len(algorithms)
    assert report["n_independent_graph_clusters_by_group"]["100|overall"] == 5
