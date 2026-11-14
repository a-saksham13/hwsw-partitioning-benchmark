import json

import pytest

from hwswbench.track_b import (
    CPU,
    FPGA,
    TrackBEdge,
    TrackBProblem,
    TrackBSchedule,
    TrackBScheduleEntry,
    TrackBTask,
    evaluate_schedule,
    exact_track_b_reference,
    serial_schedule_generation,
)


def _small_problem(name="tiny"):
    return TrackBProblem(
        name=name,
        tasks=(
            TrackBTask("a", cpu_time=5, fpga_time=2, fpga_area=1),
            TrackBTask("b", cpu_time=6, fpga_time=3, fpga_area=1),
            TrackBTask("c", cpu_time=4, fpga_time=1.5, fpga_area=2),
        ),
        edges=(
            TrackBEdge("a", "c", transfer_time=3),
            TrackBEdge("b", "c", transfer_time=2),
        ),
        fpga_area_capacity=2,
    )


def test_feasible_schedule_and_cross_domain_transfer_lag():
    problem = _small_problem()
    schedule = TrackBSchedule(
        "tiny",
        (
            TrackBScheduleEntry("a", FPGA, 0),
            TrackBScheduleEntry("b", CPU, 0),
            TrackBScheduleEntry("c", CPU, 8),
        ),
    )
    result = evaluate_schedule(problem, schedule)
    assert result.feasible
    assert result.makespan == pytest.approx(12)
    assert result.cross_domain_transfer_time == pytest.approx(3)
    assert not result.violations


def test_same_domain_edge_has_no_transfer_lag():
    problem = _small_problem()
    schedule = TrackBSchedule(
        "tiny",
        (
            TrackBScheduleEntry("a", CPU, 0),
            TrackBScheduleEntry("b", CPU, 5),
            TrackBScheduleEntry("c", CPU, 11),
        ),
    )
    result = evaluate_schedule(problem, schedule)
    assert result.feasible
    assert result.cross_domain_transfer_time == 0


def test_cpu_overlap_is_infeasible():
    problem = _small_problem()
    schedule = TrackBSchedule(
        "tiny",
        (
            TrackBScheduleEntry("a", CPU, 0),
            TrackBScheduleEntry("b", CPU, 0),
            TrackBScheduleEntry("c", CPU, 11),
        ),
    )
    result = evaluate_schedule(problem, schedule)
    assert not result.feasible
    assert any("CPU overlap" in violation for violation in result.violations)


def test_fpga_area_overload_is_infeasible():
    problem = TrackBProblem(
        name="fpga-overlap",
        tasks=(
            TrackBTask("a", 5, 2, 1),
            TrackBTask("b", 6, 3, 1),
            TrackBTask("c", 4, 1.5, 2),
        ),
        edges=(),
        fpga_area_capacity=2,
    )
    schedule = TrackBSchedule(
        "fpga-overlap",
        (
            TrackBScheduleEntry("a", FPGA, 0),
            TrackBScheduleEntry("b", FPGA, 0),
            TrackBScheduleEntry("c", FPGA, 0),
        ),
    )
    result = evaluate_schedule(problem, schedule)
    assert not result.feasible
    assert any("FPGA area capacity exceeded" in violation for violation in result.violations)


def test_missing_duplicate_and_unknown_schedule_tasks_are_reported():
    problem = _small_problem()
    schedule = TrackBSchedule(
        "tiny",
        (
            TrackBScheduleEntry("a", CPU, 0),
            TrackBScheduleEntry("a", FPGA, 0),
            TrackBScheduleEntry("unknown", CPU, 0),
        ),
    )
    result = evaluate_schedule(problem, schedule)
    assert not result.feasible
    assert any("appears 2 times" in violation for violation in result.violations)
    assert any("task b is missing" in violation for violation in result.violations)
    assert any("unknown task" in violation for violation in result.violations)


def test_serial_schedule_generation_produces_feasible_schedule():
    problem = _small_problem()
    assignment = {"a": FPGA, "b": CPU, "c": CPU}
    schedule = serial_schedule_generation(problem, assignment, ("a", "b", "c"))
    result = evaluate_schedule(problem, schedule)
    assert result.feasible
    assert result.makespan is not None


def test_serial_schedule_generation_rejects_non_topological_priority():
    problem = _small_problem()
    assignment = {"a": FPGA, "b": CPU, "c": CPU}
    with pytest.raises(ValueError, match="not topological"):
        serial_schedule_generation(problem, assignment, ("c", "a", "b"))


def test_exact_reference_enumerates_all_mode_assignments_and_orders():
    problem = _small_problem()
    result = exact_track_b_reference(problem, max_tasks=3)
    assert result.optimality_proven
    assert result.mode_assignments_examined == 2**3
    assert result.schedules_evaluated == result.mode_assignments_examined * result.topological_orders
    assert evaluate_schedule(problem, result.schedule).makespan == pytest.approx(result.makespan)


def test_exact_reference_does_not_prune_total_fpga_area_assignment():
    problem = TrackBProblem(
        name="area-sequential",
        tasks=(
            TrackBTask("a", 10, 2, 2),
            TrackBTask("b", 10, 2, 2),
        ),
        edges=(),
        fpga_area_capacity=2,
    )
    result = exact_track_b_reference(problem, max_tasks=2)
    # Both tasks may be mapped to FPGA and simply execute sequentially.
    assert result.mode_assignments_examined == 4
    assert result.schedules_evaluated == 4 * 2
    assert result.makespan == pytest.approx(4)


def test_model_rejects_cycles_unknown_edges_and_oversized_single_task():
    with pytest.raises(ValueError, match="acyclic"):
        TrackBProblem(
            "cycle",
            (TrackBTask("a", 1, 1, 1), TrackBTask("b", 1, 1, 1)),
            (TrackBEdge("a", "b", 1), TrackBEdge("b", "a", 1)),
            1,
        )
    with pytest.raises(ValueError, match="unknown task"):
        TrackBProblem(
            "unknown",
            (TrackBTask("a", 1, 1, 1),),
            (TrackBEdge("a", "x", 1),),
            1,
        )
    with pytest.raises(ValueError, match="fit individually"):
        TrackBProblem("oversize", (TrackBTask("a", 1, 1, 2),), (), 1)


def test_track_b_problem_json_roundtrip(tmp_path):
    from hwswbench.track_b.io import load_track_b_problem_json, save_track_b_problem_json

    problem = _small_problem()
    path = tmp_path / "instance.json"
    save_track_b_problem_json(problem, path, {"track": "B", "case": "unit"})
    loaded, metadata = load_track_b_problem_json(path)
    assert loaded == problem
    assert metadata == {"track": "B", "case": "unit"}
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["track"] == "B"


def test_schedule_json_roundtrip():
    from hwswbench.track_b.io import schedule_from_dict, schedule_to_dict

    schedule = TrackBSchedule(
        "tiny",
        (
            TrackBScheduleEntry("a", FPGA, 0.25),
            TrackBScheduleEntry("b", CPU, 1.5),
        ),
    )
    assert schedule_from_dict(schedule_to_dict(schedule)) == schedule


def test_cross_domain_precedence_lag_violation_is_reported():
    problem = TrackBProblem(
        name="lag-violation",
        tasks=(
            TrackBTask("source", 5, 2, 1),
            TrackBTask("sink", 4, 1, 1),
        ),
        edges=(TrackBEdge("source", "sink", transfer_time=3),),
        fpga_area_capacity=1,
    )
    schedule = TrackBSchedule(
        "lag-violation",
        (
            TrackBScheduleEntry("source", FPGA, 0),
            TrackBScheduleEntry("sink", CPU, 4),
        ),
    )
    result = evaluate_schedule(problem, schedule)
    assert not result.feasible
    assert any("precedence violation source->sink" in item for item in result.violations)
