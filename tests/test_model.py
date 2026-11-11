import pytest

from hwswbench.model import Edge, PartitioningProblem, Task


def small_problem() -> PartitioningProblem:
    return PartitioningProblem(
        name="hand_checkable",
        tasks=(
            Task("a", sw_time=10, hw_time=3, hw_area=4),
            Task("b", sw_time=8, hw_time=2, hw_area=5),
        ),
        edges=(Edge("a", "b", comm_cost=6),),
        hw_area_limit=5,
    )


def test_all_software_assignment_has_no_boundary_cost():
    problem = small_problem()
    result = problem.evaluate((0, 0))
    assert result.execution_cost == 18
    assert result.communication_cost == 0
    assert result.objective == 18
    assert result.feasible


def test_cross_boundary_communication_cost_is_counted_once():
    problem = small_problem()
    result = problem.evaluate((1, 0))
    assert result.execution_cost == 11
    assert result.communication_cost == 6
    assert result.objective == 17
    assert result.hardware_area == 4
    assert result.feasible


def test_area_constraint_is_enforced():
    problem = small_problem()
    result = problem.evaluate((1, 1))
    assert result.hardware_area == 9
    assert not result.feasible


def test_invalid_assignment_length_is_rejected():
    with pytest.raises(ValueError):
        small_problem().evaluate((0,))


def test_non_binary_assignment_is_rejected():
    with pytest.raises(ValueError):
        small_problem().evaluate((0, 2))


def test_cycle_is_rejected():
    with pytest.raises(ValueError, match="acyclic"):
        PartitioningProblem(
            name="cycle",
            tasks=(Task("a", 1, 1, 1), Task("b", 1, 1, 1)),
            edges=(Edge("a", "b", 1), Edge("b", "a", 1)),
            hw_area_limit=1,
        )


def test_unknown_edge_endpoint_is_rejected():
    with pytest.raises(ValueError, match="unknown task"):
        PartitioningProblem(
            name="bad_edge",
            tasks=(Task("a", 1, 1, 1),),
            edges=(Edge("a", "b", 1),),
            hw_area_limit=1,
        )
