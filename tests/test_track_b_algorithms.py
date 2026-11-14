import pytest

from hwswbench.track_b import (
    CPU,
    FPGA,
    TrackBEdge,
    TrackBProblem,
    TrackBTask,
    evaluate_schedule,
    genetic_algorithm,
    heft_scheduling,
    list_scheduling,
    tabu_search,
)


def _problem(name="m9-test"):
    return TrackBProblem(
        name=name,
        tasks=(
            TrackBTask("a", 8, 3, 1),
            TrackBTask("b", 10, 4, 2),
            TrackBTask("c", 7, 2, 1),
            TrackBTask("d", 12, 5, 2),
            TrackBTask("e", 6, 2, 1),
            TrackBTask("f", 9, 3, 1),
        ),
        edges=(
            TrackBEdge("a", "c", 1.5),
            TrackBEdge("b", "c", 2.0),
            TrackBEdge("c", "d", 1.0),
            TrackBEdge("c", "e", 1.0),
            TrackBEdge("d", "f", 1.5),
            TrackBEdge("e", "f", 1.0),
        ),
        fpga_area_capacity=3,
    )


@pytest.mark.parametrize("algorithm", [list_scheduling, heft_scheduling])
def test_constructive_algorithms_return_feasible_schedule(algorithm):
    problem = _problem()
    result = algorithm(problem)
    checked = evaluate_schedule(problem, result.schedule)
    assert checked.feasible
    assert checked.makespan == pytest.approx(result.makespan)
    assert result.evaluations == 1
    assert result.seed is None


def test_heft_and_list_are_distinct_algorithm_labels():
    problem = _problem()
    assert list_scheduling(problem).algorithm == "list_scheduling"
    assert heft_scheduling(problem).algorithm == "heft"


def test_ga_respects_candidate_evaluation_budget_and_is_reproducible():
    problem = _problem()
    first = genetic_algorithm(problem, seed=17, evaluation_budget=35, population_size=10)
    second = genetic_algorithm(problem, seed=17, evaluation_budget=35, population_size=10)
    assert first.evaluations == 35
    assert first.makespan == pytest.approx(second.makespan)
    assert first.schedule == second.schedule
    assert evaluate_schedule(problem, first.schedule).feasible


def test_tabu_respects_candidate_evaluation_budget_and_is_reproducible():
    problem = _problem()
    first = tabu_search(problem, seed=23, evaluation_budget=45)
    second = tabu_search(problem, seed=23, evaluation_budget=45)
    assert first.evaluations == 45
    assert first.makespan == pytest.approx(second.makespan)
    assert first.schedule == second.schedule
    assert evaluate_schedule(problem, first.schedule).feasible


def test_ga_and_tabu_reject_invalid_budgets():
    problem = _problem()
    with pytest.raises(ValueError, match="at least 1"):
        genetic_algorithm(problem, seed=1, evaluation_budget=0)
    with pytest.raises(ValueError, match="at least 1"):
        tabu_search(problem, seed=1, evaluation_budget=0)


def test_every_algorithm_uses_only_cpu_or_fpga_modes():
    problem = _problem()
    results = [
        list_scheduling(problem),
        heft_scheduling(problem),
        genetic_algorithm(problem, seed=2, evaluation_budget=15, population_size=5),
        tabu_search(problem, seed=2, evaluation_budget=15),
    ]
    for result in results:
        assert {entry.mode for entry in result.schedule.entries} <= {CPU, FPGA}
        assert len(result.schedule.entries) == problem.n_tasks
