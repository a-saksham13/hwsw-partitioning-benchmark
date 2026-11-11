import hashlib
import json

import pytest

from hwswbench.suite import (
    AREA_PROFILES,
    COMMUNICATION_PROFILES,
    GRAPH_FAMILIES,
    build_core_suite,
    generate_benchmark_instance,
)


@pytest.mark.parametrize("family", GRAPH_FAMILIES)
def test_each_graph_family_generates_valid_dag(family):
    problem, metadata = generate_benchmark_instance(
        n_tasks=30,
        graph_family=family,
        communication_profile="balanced",
        area_profile="moderate",
        seed=1234,
    )
    assert problem.n_tasks == 30
    assert len(problem.edges) > 0
    assert metadata["graph_metrics"]["n_edges"] == len(problem.edges)
    # PartitioningProblem construction itself validates acyclicity.
    assert metadata["graph_metrics"]["critical_path_nodes"] >= 1


def test_chain_and_fork_join_have_expected_structure():
    chain, _ = generate_benchmark_instance(
        n_tasks=8,
        graph_family="chain",
        communication_profile="balanced",
        area_profile="moderate",
        seed=9,
    )
    fork_join, _ = generate_benchmark_instance(
        n_tasks=8,
        graph_family="fork_join",
        communication_profile="balanced",
        area_profile="moderate",
        seed=9,
    )
    assert len(chain.edges) == 7
    assert len(fork_join.edges) == 12
    assert all(edge.src == "t0000" or edge.dst == "t0007" for edge in fork_join.edges)


def test_cost_profiles_are_normalized_and_paired():
    instances = {
        profile: generate_benchmark_instance(
            n_tasks=40,
            graph_family="layered",
            communication_profile=profile,
            area_profile="moderate",
            seed=5678,
        )
        for profile in COMMUNICATION_PROFILES
    }
    reference_problem, _ = instances["compute_dominant"]
    reference_endpoints = [(edge.src, edge.dst) for edge in reference_problem.edges]

    for profile, (problem, metadata) in instances.items():
        assert problem.tasks == reference_problem.tasks
        assert [(edge.src, edge.dst) for edge in problem.edges] == reference_endpoints
        actual_ratio = metadata["cost_metrics"]["normalized_communication_ratio"]
        assert actual_ratio == pytest.approx(COMMUNICATION_PROFILES[profile], rel=1e-10)


def test_area_profiles_change_only_capacity():
    instances = {
        profile: generate_benchmark_instance(
            n_tasks=25,
            graph_family="sparse_random",
            communication_profile="balanced",
            area_profile=profile,
            seed=99,
        )[0]
        for profile in AREA_PROFILES
    }
    tight = instances["tight"]
    for problem in instances.values():
        assert problem.tasks == tight.tasks
        assert problem.edges == tight.edges
    assert instances["tight"].hw_area_limit < instances["moderate"].hw_area_limit
    assert instances["moderate"].hw_area_limit < instances["loose"].hw_area_limit


def test_generator_rejects_invalid_inputs():
    with pytest.raises(ValueError, match="at least 3"):
        generate_benchmark_instance(
            n_tasks=2,
            graph_family="chain",
            communication_profile="balanced",
            area_profile="tight",
            seed=1,
        )
    with pytest.raises(ValueError, match="graph_family"):
        generate_benchmark_instance(
            n_tasks=10,
            graph_family="unknown",
            communication_profile="balanced",
            area_profile="tight",
            seed=1,
        )


def test_suite_builds_expected_factorial_design(tmp_path):
    manifest = build_core_suite(
        tmp_path / "mini_suite",
        master_seed=2026,
        sizes=(8, 10),
        replicates=1,
    )
    expected = len(GRAPH_FAMILIES) * 2 * len(COMMUNICATION_PROFILES) * len(AREA_PROFILES)
    assert manifest["design"]["n_instances"] == expected
    assert len(manifest["instances"]) == expected
    loaded_manifest = json.loads((tmp_path / "mini_suite" / "manifest.json").read_text())
    assert loaded_manifest["suite_id"] == manifest["suite_id"]
    for entry in manifest["instances"]:
        instance_path = tmp_path / "mini_suite" / entry["path"]
        assert instance_path.exists()
        assert len(entry["sha256"]) == 64
        assert hashlib.sha256(instance_path.read_bytes()).hexdigest() == entry["sha256"]


def test_exact_reference_archive_matches_frozen_instances(tmp_path):
    from hwswbench.reference_cli import build_exact_references

    suite_root = tmp_path / "suite"
    build_core_suite(suite_root, master_seed=777, sizes=(8, 10), replicates=1)
    references = build_exact_references(
        suite_root,
        tmp_path / "exact.json",
        max_tasks=8,
    )
    assert references["n_references"] == (
        len(GRAPH_FAMILIES) * len(COMMUNICATION_PROFILES) * len(AREA_PROFILES)
    )
    assert all(item["optimality_proven"] for item in references["references"])
    assert all(item["objective_evaluations"] == 2**8 for item in references["references"])


def test_suite_generation_is_byte_reproducible(tmp_path):
    first = build_core_suite(
        tmp_path / "first", master_seed=31415, sizes=(8, 9), replicates=1
    )
    second = build_core_suite(
        tmp_path / "second", master_seed=31415, sizes=(8, 9), replicates=1
    )
    assert first == second
