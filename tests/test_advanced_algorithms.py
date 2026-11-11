import pytest

from hwswbench.advanced_algorithms import (
    fm_partitioning,
    iterated_hill_climbing,
    tabu_search,
    tabu_search_diversified,
)
from hwswbench.algorithms import exact_enumeration
from hwswbench.model import Edge, PartitioningProblem, Task
from hwswbench.synthetic import generate_random_dag


STOCHASTIC_ALGORITHMS = (tabu_search, tabu_search_diversified, iterated_hill_climbing)


def small_problem():
    return PartitioningProblem(
        name="advanced_algorithm_test",
        tasks=(
            Task("a", sw_time=20, hw_time=3, hw_area=2),
            Task("b", sw_time=18, hw_time=4, hw_area=2),
            Task("c", sw_time=15, hw_time=5, hw_area=3),
            Task("d", sw_time=10, hw_time=6, hw_area=1),
            Task("e", sw_time=12, hw_time=4, hw_area=2),
        ),
        edges=(
            Edge("a", "b", 2),
            Edge("a", "c", 3),
            Edge("b", "d", 2),
            Edge("c", "d", 2),
            Edge("d", "e", 1),
        ),
        hw_area_limit=5,
    )


def assert_valid_solution(problem, result, expected_budget):
    assert result.evaluations == expected_budget
    assert result.evaluation.feasible
    assert len(result.assignment) == problem.n_tasks
    assert all(bit in (0, 1) for bit in result.assignment)
    assert len(result.best_objective_history) == expected_budget
    assert all(
        result.best_objective_history[index]
        <= result.best_objective_history[index - 1] + 1e-12
        for index in range(1, len(result.best_objective_history))
    )
    assert result.best_objective_history[-1] == pytest.approx(result.evaluation.objective)


@pytest.mark.parametrize(
    "algorithm,extra_kwargs",
    [
        (tabu_search, {"tabu_tenure": 5}),
        (tabu_search_diversified, {"tabu_tenure": 5, "swap_candidates": 5}),
        (iterated_hill_climbing, {"perturbation_size": 2}),
        (fm_partitioning, {}),
    ],
)
def test_m6_algorithms_respect_budget_and_area_feasibility(algorithm, extra_kwargs):
    problem = generate_random_dag(n_tasks=12, seed=17)
    if algorithm is fm_partitioning:
        result = algorithm(problem, max_evaluations=83)
    else:
        result = algorithm(problem, max_evaluations=83, seed=91, **extra_kwargs)
    assert_valid_solution(problem, result, 83)
    assert result.evaluation.hardware_area <= problem.hw_area_limit + 1e-9


@pytest.mark.parametrize("algorithm", STOCHASTIC_ALGORITHMS)
def test_stochastic_m6_algorithms_are_seed_reproducible(algorithm):
    problem = generate_random_dag(n_tasks=14, seed=31)
    first = algorithm(problem, max_evaluations=107, seed=2026)
    second = algorithm(problem, max_evaluations=107, seed=2026)
    assert first.assignment == second.assignment
    assert first.evaluation == second.evaluation
    assert first.best_objective_history == second.best_objective_history


def test_fm_style_algorithm_is_deterministic_and_has_no_seed():
    problem = generate_random_dag(n_tasks=12, seed=19)
    first = fm_partitioning(problem, max_evaluations=120)
    second = fm_partitioning(problem, max_evaluations=120)
    assert first.seed is None
    assert first.assignment == second.assignment
    assert first.evaluation == second.evaluation
    assert first.best_objective_history == second.best_objective_history


def test_m6_algorithms_do_not_beat_exact_optimum():
    problem = small_problem()
    optimum = exact_enumeration(problem).evaluation.objective
    methods = (
        lambda: tabu_search(problem, max_evaluations=300, seed=4),
        lambda: tabu_search_diversified(problem, max_evaluations=300, seed=4),
        lambda: iterated_hill_climbing(problem, max_evaluations=300, seed=4),
        lambda: fm_partitioning(problem, max_evaluations=300),
    )
    for method in methods:
        result = method()
        assert result.evaluation.objective >= optimum - 1e-12
        assert result.evaluation.feasible


def test_tabu_search_rejects_invalid_tenure():
    problem = small_problem()
    with pytest.raises(ValueError, match="tabu_tenure"):
        tabu_search(problem, tabu_tenure=0)
    with pytest.raises(ValueError, match="tenure_jitter"):
        tabu_search(problem, tenure_jitter=-1)


def test_fm_search_rejects_invalid_budget():
    with pytest.raises(ValueError, match="at least 1"):
        fm_partitioning(small_problem(), max_evaluations=0)


def test_iterated_hill_climbing_rejects_invalid_perturbation():
    problem = small_problem()
    with pytest.raises(ValueError, match="positive integer"):
        iterated_hill_climbing(problem, perturbation_size=0)
    with pytest.raises(ValueError, match="cannot exceed"):
        iterated_hill_climbing(problem, perturbation_size=problem.n_tasks + 1)


def test_no_feasible_hardware_move_terminates_ihc_cleanly():
    problem = PartitioningProblem(
        name="no_hardware_task_fits",
        tasks=(Task("a", 10, 1, 3), Task("b", 12, 2, 4)),
        edges=(Edge("a", "b", 1),),
        hw_area_limit=2,
    )
    result = iterated_hill_climbing(problem, max_evaluations=50, seed=1)
    assert result.assignment == (0, 0)
    assert result.evaluation.feasible
    assert result.evaluations <= 50


def test_diversified_tabu_search_has_seeded_solution_diversity():
    problem = generate_random_dag(n_tasks=40, seed=814)
    assignments = {
        tabu_search_diversified(
            problem,
            max_evaluations=1_000,
            seed=seed,
            swap_candidates=12,
        ).assignment
        for seed in range(12)
    }
    # This is a regression guard against reverting to a fixed all-software
    # start plus deterministic index tie-breaking. It is not a quality claim.
    assert len(assignments) >= 3


def test_diversified_tabu_search_parameters_are_validated():
    problem = small_problem()
    with pytest.raises(ValueError, match="swap_candidates"):
        tabu_search_diversified(problem, swap_candidates=-1)
    with pytest.raises(ValueError, match="move_tolerance_fraction"):
        tabu_search_diversified(problem, move_tolerance_fraction=0.1)


def test_diversified_tabu_search_can_disable_exchange_moves():
    problem = small_problem()
    first = tabu_search_diversified(
        problem, max_evaluations=120, seed=12, swap_candidates=0,
    )
    second = tabu_search_diversified(
        problem, max_evaluations=120, seed=12, swap_candidates=0,
    )
    assert first.assignment == second.assignment
    assert first.best_objective_history == second.best_objective_history


def test_diversified_tabu_search_uses_exchange_moves_to_escape_one_flip_trap():
    problem = PartitioningProblem(
        name="exchange_escape",
        tasks=(
            Task("a", sw_time=20, hw_time=9, hw_area=4),
            Task("b", sw_time=20, hw_time=11, hw_area=3),
            Task("c", sw_time=20, hw_time=12, hw_area=2),
        ),
        edges=(),
        hw_area_limit=5,
    )
    one_flip = tabu_search(problem, max_evaluations=12, seed=7)
    diversified = tabu_search_diversified(problem, max_evaluations=12, seed=7)
    assert one_flip.evaluation.feasible and diversified.evaluation.feasible
    assert diversified.evaluation.objective <= one_flip.evaluation.objective
    assert diversified.evaluation.objective == pytest.approx(43.0)
    assert diversified.evaluations <= 12
