import pytest

from hwswbench.algorithms import exact_enumeration
from hwswbench.model import Edge, PartitioningProblem, Task
from hwswbench.stochastic import (
    binary_particle_swarm_optimization,
    genetic_algorithm,
    random_search,
    simulated_annealing,
)
from hwswbench.synthetic import generate_random_dag


ALGORITHMS = [
    random_search,
    simulated_annealing,
    genetic_algorithm,
    binary_particle_swarm_optimization,
]


def small_problem():
    return PartitioningProblem(
        name="stochastic_test",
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


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_stochastic_algorithms_respect_evaluation_budget_and_feasibility(algorithm):
    problem = generate_random_dag(n_tasks=12, seed=11)
    kwargs = {"max_evaluations": 73, "seed": 29}
    if algorithm is genetic_algorithm:
        kwargs["population_size"] = 12
    elif algorithm is binary_particle_swarm_optimization:
        kwargs["swarm_size"] = 12

    result = algorithm(problem, **kwargs)

    assert result.evaluations == 73
    assert result.feasible_evaluations <= result.evaluations
    assert result.evaluation.feasible
    assert len(result.assignment) == problem.n_tasks
    assert all(bit in (0, 1) for bit in result.assignment)
    assert len(result.best_objective_history) == result.evaluations
    assert all(
        result.best_objective_history[index]
        <= result.best_objective_history[index - 1] + 1e-12
        for index in range(1, len(result.best_objective_history))
    )
    assert result.best_objective_history[-1] == pytest.approx(result.evaluation.objective)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_stochastic_algorithms_are_seed_reproducible(algorithm):
    problem = generate_random_dag(n_tasks=15, seed=17)
    kwargs = {"max_evaluations": 91, "seed": 1234}
    if algorithm is genetic_algorithm:
        kwargs["population_size"] = 15
    elif algorithm is binary_particle_swarm_optimization:
        kwargs["swarm_size"] = 15

    first = algorithm(problem, **kwargs)
    second = algorithm(problem, **kwargs)

    assert first.assignment == second.assignment
    assert first.evaluation == second.evaluation
    assert first.evaluations == second.evaluations
    assert first.best_objective_history == second.best_objective_history


def test_random_search_keeps_all_software_as_feasible_fallback():
    problem = PartitioningProblem(
        name="zero_capacity",
        tasks=(Task("a", 10, 1, 2), Task("b", 10, 1, 2)),
        edges=(Edge("a", "b", 1),),
        hw_area_limit=0,
    )
    result = random_search(problem, max_evaluations=20, seed=1)
    assert result.assignment == (0, 0)
    assert result.evaluation.feasible


def test_ga_and_bpso_repair_candidates_to_feasible_assignments():
    problem = small_problem()
    ga = genetic_algorithm(problem, max_evaluations=100, seed=5, population_size=10)
    bpso = binary_particle_swarm_optimization(
        problem, max_evaluations=100, seed=5, swarm_size=10
    )
    assert ga.evaluation.feasible
    assert bpso.evaluation.feasible


def test_stochastic_algorithms_do_not_beat_exact_optimum():
    problem = small_problem()
    optimum = exact_enumeration(problem).evaluation.objective
    for algorithm in ALGORITHMS:
        kwargs = {"max_evaluations": 500, "seed": 7}
        if algorithm is genetic_algorithm:
            kwargs["population_size"] = 20
        elif algorithm is binary_particle_swarm_optimization:
            kwargs["swarm_size"] = 20
        result = algorithm(problem, **kwargs)
        assert result.evaluation.objective >= optimum - 1e-12


def test_invalid_budgets_and_parameters_are_rejected():
    problem = small_problem()
    with pytest.raises(ValueError):
        random_search(problem, max_evaluations=0)
    with pytest.raises(TypeError):
        random_search(problem, max_evaluations=1.5)
    with pytest.raises(ValueError):
        simulated_annealing(problem, cooling_rate=1.0)
    with pytest.raises(ValueError):
        genetic_algorithm(problem, population_size=1)
    with pytest.raises(ValueError):
        binary_particle_swarm_optimization(problem, swarm_size=1)


def test_milp_matches_exact_enumeration_on_small_problem():
    pytest.importorskip("scipy.optimize")
    from hwswbench.ilp import milp_partitioning

    problem = small_problem()
    exact = exact_enumeration(problem)
    milp = milp_partitioning(problem)
    assert milp.evaluation.objective == pytest.approx(exact.evaluation.objective)
    assert milp.evaluation.feasible
    assert milp.optimality_proven is True
    assert milp.evaluations == 1  # final canonical verification call only


def test_milp_honours_time_limit_and_reports_gap_status():
    pytest.importorskip("scipy.optimize")
    from hwswbench.ilp import milp_partitioning

    problem = small_problem()
    result = milp_partitioning(problem, relative_mip_gap=0.05)
    assert result.evaluation.feasible
    # Even an optimal status with a non-zero requested gap is not labelled as
    # a mathematically exact proof by this wrapper.
    assert result.optimality_proven is False
