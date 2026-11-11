from hwswbench.algorithms import exact_enumeration, greedy_improvement
from hwswbench.model import Edge, PartitioningProblem, Task
from hwswbench.synthetic import generate_random_dag


def test_exact_solver_finds_best_hand_computed_assignment():
    problem = PartitioningProblem(
        name="exact_check",
        tasks=(
            Task("a", sw_time=10, hw_time=2, hw_area=2),
            Task("b", sw_time=10, hw_time=2, hw_area=2),
        ),
        edges=(Edge("a", "b", comm_cost=1),),
        hw_area_limit=2,
    )
    result = exact_enumeration(problem)
    # One task in HW and one in SW costs 2 + 10 + 1 = 13.
    assert result.evaluation.objective == 13
    assert result.evaluation.feasible
    assert result.evaluations == 4


def test_greedy_returns_feasible_solution():
    problem = generate_random_dag(n_tasks=12, seed=11)
    result = greedy_improvement(problem)
    assert result.evaluation.feasible
    assert len(result.assignment) == problem.n_tasks


def test_generator_is_reproducible():
    first = generate_random_dag(n_tasks=15, seed=123)
    second = generate_random_dag(n_tasks=15, seed=123)
    assert first == second


def test_exact_solver_rejects_oversized_instance():
    problem = generate_random_dag(n_tasks=5, seed=9)
    try:
        exact_enumeration(problem, max_tasks=4)
    except ValueError as error:
        assert "limited to 4" in str(error)
    else:
        raise AssertionError("expected ValueError")


def test_greedy_respects_optional_evaluation_budget():
    problem = generate_random_dag(n_tasks=12, seed=22)
    result = greedy_improvement(problem, max_evaluations=7)
    assert result.evaluations == 7
    assert result.feasible_evaluations == 7
    assert result.evaluation.feasible
    assert len(result.best_objective_history) == 7


def test_greedy_rejects_invalid_evaluation_budget():
    problem = generate_random_dag(n_tasks=5, seed=9)
    try:
        greedy_improvement(problem, max_evaluations=0)
    except ValueError as error:
        assert "at least 1" in str(error)
    else:
        raise AssertionError("expected ValueError")


def test_exact_enumeration_marks_optimality_proven():
    problem = generate_random_dag(n_tasks=5, seed=31)
    result = exact_enumeration(problem)
    assert result.optimality_proven is True
