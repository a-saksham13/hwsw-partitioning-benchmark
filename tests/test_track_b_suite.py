import hashlib
import json

import pytest

from hwswbench.track_b.exact import exact_track_b_reference
from hwswbench.track_b.io import load_track_b_problem_json
from hwswbench.track_b.synthetic import (
    AREA_PROFILES,
    COMMUNICATION_PROFILES,
    GRAPH_FAMILIES,
    build_track_b_suite,
    generate_track_b_instance,
)


@pytest.mark.parametrize("family", GRAPH_FAMILIES)
def test_track_b_generator_builds_valid_dags(family):
    problem, metadata = generate_track_b_instance(
        n_tasks=12,
        graph_family=family,
        communication_profile="low",
        area_profile="tight",
        seed=101,
    )
    assert problem.n_tasks == 12
    assert metadata["n_edges"] == len(problem.edges)
    assert problem.fpga_area_capacity >= max(task.fpga_area for task in problem.tasks)


def test_paired_profiles_preserve_tasks_and_topology():
    records = {}
    for comm in COMMUNICATION_PROFILES:
        for area in AREA_PROFILES:
            records[(comm, area)] = generate_track_b_instance(
                n_tasks=10,
                graph_family="layered",
                communication_profile=comm,
                area_profile=area,
                seed=707,
            )[0]
    baseline = records[("low", "tight")]
    baseline_endpoints = [(edge.src, edge.dst) for edge in baseline.edges]
    for (comm, area), problem in records.items():
        assert problem.tasks == baseline.tasks
        assert [(edge.src, edge.dst) for edge in problem.edges] == baseline_endpoints
        if comm == "low":
            assert [edge.transfer_time for edge in problem.edges] == [
                edge.transfer_time for edge in baseline.edges
            ]
    assert records[("low", "tight")].fpga_area_capacity < records[("low", "moderate")].fpga_area_capacity
    assert records[("high", "tight")].edges[0].transfer_time > records[("low", "tight")].edges[0].transfer_time


def test_suite_builds_paired_factorial_design_and_hashes(tmp_path):
    root = tmp_path / "track_b"
    manifest = build_track_b_suite(
        root,
        master_seed=42,
        sizes=(6, 8),
        replicates=2,
        families=("chain", "fork_join"),
    )
    expected = 2 * 2 * len(COMMUNICATION_PROFILES) * len(AREA_PROFILES) * 2
    assert manifest["design"]["n_instances"] == expected
    assert manifest["design"]["n_skeletons"] == 2 * 2 * 2
    loaded = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["suite_id"] == manifest["suite_id"]
    for item in loaded["instances"]:
        path = root / item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
        problem, metadata = load_track_b_problem_json(path)
        assert problem.name == item["instance_id"]
        assert metadata["track"] == "B"


def test_generation_is_byte_reproducible(tmp_path):
    first = build_track_b_suite(
        tmp_path / "first", master_seed=123, sizes=(6,), replicates=1, families=("chain",)
    )
    second = build_track_b_suite(
        tmp_path / "second", master_seed=123, sizes=(6,), replicates=1, families=("chain",)
    )
    assert first == second


def test_exact_reference_for_small_generated_instance_is_feasible():
    problem, _ = generate_track_b_instance(
        n_tasks=6,
        graph_family="fork_join",
        communication_profile="high",
        area_profile="tight",
        seed=2026,
    )
    result = exact_track_b_reference(problem, max_tasks=6)
    assert result.optimality_proven
    assert result.mode_assignments_examined == 2**6
    assert result.makespan > 0


def test_generator_rejects_bad_inputs():
    with pytest.raises(ValueError, match="at least 2"):
        generate_track_b_instance(
            n_tasks=1,
            graph_family="chain",
            communication_profile="low",
            area_profile="tight",
            seed=1,
        )
    with pytest.raises(ValueError, match="graph_family"):
        generate_track_b_instance(
            n_tasks=6,
            graph_family="not-a-family",
            communication_profile="low",
            area_profile="tight",
            seed=1,
        )


def test_exact_reference_builder_writes_hash_checked_archive(tmp_path):
    from hwswbench.track_b.reference_cli import build_track_b_exact_references

    suite_root = tmp_path / "suite"
    build_track_b_suite(
        suite_root,
        master_seed=2026,
        sizes=(6, 8),
        replicates=1,
        families=("chain",),
    )
    output = tmp_path / "track_b_exact.json"
    payload = build_track_b_exact_references(
        suite_root,
        output,
        max_tasks=6,
        max_schedules=100_000,
    )
    assert payload["n_references"] == 4
    assert output.exists()
    for reference in payload["references"]:
        assert reference["optimality_proven"]
        assert reference["instance_sha256"]
        assert reference["schedules_evaluated"] == (
            reference["mode_assignments_examined"] * reference["topological_orders"]
        )
