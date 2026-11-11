"""Seeded stochastic optimizers for the Track A partitioning problem.

All methods use :meth:`PartitioningProblem.evaluate` as the single objective and
feasibility oracle. ``max_evaluations`` counts every oracle call, including calls
on infeasible candidates. This makes the primary search budget comparable across
algorithms; wall-clock time is recorded separately and is machine-dependent.
"""

from __future__ import annotations

import math
import random
import time
from typing import Sequence

from .algorithms import Solution
from .model import Evaluation, PartitioningProblem


def _validate_budget(max_evaluations: int) -> None:
    if isinstance(max_evaluations, bool) or not isinstance(max_evaluations, int):
        raise TypeError("max_evaluations must be an integer")
    if max_evaluations < 1:
        raise ValueError("max_evaluations must be at least 1")


def _validate_probability(value: float, name: str) -> None:
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")


def _random_feasible_assignment(
    problem: PartitioningProblem,
    rng: random.Random,
) -> tuple[int, ...]:
    """Generate a random feasible assignment using randomized greedy packing.

    This is not uniform sampling over all feasible bitstrings. It is used only
    to initialize GA/BPSO populations; the sampling bias is documented so it
    can be changed or studied in a future benchmark version.
    """
    indices = list(range(problem.n_tasks))
    rng.shuffle(indices)
    assignment = [0] * problem.n_tasks
    remaining_area = problem.hw_area_limit
    for index in indices:
        task = problem.tasks[index]
        if task.hw_area <= remaining_area and rng.random() < 0.5:
            assignment[index] = 1
            remaining_area -= task.hw_area
    return tuple(assignment)


def _repair_to_feasible(
    problem: PartitioningProblem,
    assignment: Sequence[int],
    rng: random.Random,
) -> tuple[int, ...]:
    """Repair a binary assignment by randomly moving HW tasks to software."""
    if len(assignment) != problem.n_tasks:
        raise ValueError("assignment length does not match problem")
    if any(bit not in (0, 1, False, True) for bit in assignment):
        raise ValueError("assignment values must be binary")
    repaired = [int(bit) for bit in assignment]

    area = sum(task.hw_area for task, bit in zip(problem.tasks, repaired) if bit)
    selected = [i for i, bit in enumerate(repaired) if bit]
    rng.shuffle(selected)
    for index in selected:
        if area <= problem.hw_area_limit + 1e-9:
            break
        repaired[index] = 0
        area -= problem.tasks[index].hw_area
    return tuple(repaired)


class _SearchState:
    """Mutable accounting shared by stochastic optimizers."""

    def __init__(self, problem: PartitioningProblem, algorithm: str, seed: int | None) -> None:
        self.problem = problem
        self.algorithm = algorithm
        self.seed = seed
        self.best_assignment: tuple[int, ...] | None = None
        self.best_evaluation: Evaluation | None = None
        self.evaluations = 0
        self.feasible_evaluations = 0
        self.best_history: list[float] = []

    def evaluate(self, assignment: Sequence[int]) -> Evaluation:
        result = self.problem.evaluate(assignment)
        self.evaluations += 1
        if result.feasible:
            self.feasible_evaluations += 1
            if (
                self.best_evaluation is None
                or result.objective < self.best_evaluation.objective - 1e-12
            ):
                self.best_assignment = tuple(int(bit) for bit in assignment)
                self.best_evaluation = result
        if self.best_evaluation is None:
            # Every valid problem has a feasible all-software assignment; all
            # public optimizers evaluate it before evaluating any other point.
            raise RuntimeError("search state has not been initialized with a feasible point")
        self.best_history.append(self.best_evaluation.objective)
        return result

    def solution(self, started_at: float) -> Solution:
        if self.best_assignment is None or self.best_evaluation is None:
            raise RuntimeError("optimizer did not evaluate a feasible assignment")
        return Solution(
            algorithm=self.algorithm,
            assignment=self.best_assignment,
            evaluation=self.best_evaluation,
            runtime_seconds=time.perf_counter() - started_at,
            evaluations=self.evaluations,
            seed=self.seed,
            best_objective_history=tuple(self.best_history),
            feasible_evaluations=self.feasible_evaluations,
        )


def random_search(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
    seed: int = 0,
) -> Solution:
    """Sample independent random bitstrings and retain the best feasible one.

    Infeasible samples are evaluated and counted against the budget, then
    rejected. The all-software assignment is evaluated first as a guaranteed
    feasible incumbent. Random bitstrings are sampled with independent p=0.5
    hardware assignments.
    """
    _validate_budget(max_evaluations)
    rng = random.Random(seed)
    started_at = time.perf_counter()
    state = _SearchState(problem, "random_search", seed)
    state.evaluate(problem.all_software_assignment())

    while state.evaluations < max_evaluations:
        candidate = tuple(rng.getrandbits(1) for _ in range(problem.n_tasks))
        state.evaluate(candidate)

    return state.solution(started_at)


def simulated_annealing(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
    seed: int = 0,
    initial_temperature: float = 10.0,
    cooling_rate: float = 0.995,
    minimum_temperature: float = 1e-8,
) -> Solution:
    """Single-bit-flip simulated annealing with an area-feasibility constraint.

    The current state starts at all-software. Every proposed neighbour is
    evaluated and consumes one evaluation, even when infeasible. Infeasible
    neighbours are rejected. Temperature is reduced geometrically after each
    proposal. Temperature units are objective-cost units and should be tuned on
    development instances, not on the held-out test suite.
    """
    _validate_budget(max_evaluations)
    if not math.isfinite(initial_temperature) or initial_temperature <= 0:
        raise ValueError("initial_temperature must be finite and positive")
    if not math.isfinite(cooling_rate) or not 0.0 < cooling_rate < 1.0:
        raise ValueError("cooling_rate must be between 0 and 1 (exclusive)")
    if not math.isfinite(minimum_temperature) or minimum_temperature <= 0:
        raise ValueError("minimum_temperature must be finite and positive")

    rng = random.Random(seed)
    started_at = time.perf_counter()
    state = _SearchState(problem, "simulated_annealing", seed)
    current_assignment = problem.all_software_assignment()
    current_evaluation = state.evaluate(current_assignment)
    temperature = initial_temperature

    while state.evaluations < max_evaluations:
        index = rng.randrange(problem.n_tasks)
        candidate_list = list(current_assignment)
        candidate_list[index] = 1 - candidate_list[index]
        candidate = tuple(candidate_list)
        candidate_evaluation = state.evaluate(candidate)

        if candidate_evaluation.feasible:
            delta = candidate_evaluation.objective - current_evaluation.objective
            if delta <= 0.0:
                accept = True
            else:
                exponent = -delta / max(temperature, minimum_temperature)
                accept = rng.random() < math.exp(max(-745.0, exponent))
            if accept:
                current_assignment = candidate
                current_evaluation = candidate_evaluation

        temperature = max(minimum_temperature, temperature * cooling_rate)

    return state.solution(started_at)


def genetic_algorithm(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
    seed: int = 0,
    population_size: int = 40,
    crossover_probability: float = 0.9,
    mutation_probability: float | None = None,
    tournament_size: int = 3,
    elitism: int = 1,
) -> Solution:
    """Binary genetic algorithm with randomized feasibility repair.

    The initial population contains all-software plus randomized feasible
    assignments. Uniform crossover and bit-flip mutation are used. Offspring
    are repaired to satisfy the hardware-area constraint before evaluation.
    Each offspring evaluation (including a duplicate) consumes one unit of the
    budget. Default mutation probability is 1 / number_of_tasks.
    """
    _validate_budget(max_evaluations)
    if (
        isinstance(population_size, bool)
        or not isinstance(population_size, int)
        or population_size < 2
    ):
        raise ValueError("population_size must be an integer of at least 2")
    _validate_probability(crossover_probability, "crossover_probability")
    if mutation_probability is None:
        mutation_probability = 1.0 / problem.n_tasks
    _validate_probability(mutation_probability, "mutation_probability")
    if (
        isinstance(tournament_size, bool)
        or not isinstance(tournament_size, int)
        or tournament_size < 1
    ):
        raise ValueError("tournament_size must be an integer of at least 1")
    if isinstance(elitism, bool) or not isinstance(elitism, int) or elitism < 0:
        raise ValueError("elitism must be a non-negative integer")
    if elitism >= population_size:
        raise ValueError("elitism must be smaller than population_size")

    rng = random.Random(seed)
    started_at = time.perf_counter()
    state = _SearchState(problem, "genetic_algorithm", seed)
    population: list[tuple[int, ...]] = []
    scores: list[Evaluation] = []

    initial_population_size = min(population_size, max_evaluations)
    initial_candidates = [problem.all_software_assignment()]
    initial_candidates.extend(
        _random_feasible_assignment(problem, rng)
        for _ in range(initial_population_size - 1)
    )
    for candidate in initial_candidates:
        scores.append(state.evaluate(candidate))
        population.append(candidate)

    def tournament_index() -> int:
        count = min(tournament_size, len(population))
        contestants = rng.sample(range(len(population)), count)
        return min(contestants, key=lambda idx: scores[idx].objective)

    while state.evaluations < max_evaluations:
        # Elitism is based on the current population; global best is tracked by state.
        elite_count = min(elitism, len(population))
        ranked = sorted(range(len(population)), key=lambda idx: scores[idx].objective)
        next_population = [population[idx] for idx in ranked[:elite_count]]
        next_scores = [scores[idx] for idx in ranked[:elite_count]]

        while state.evaluations < max_evaluations:
            parent_a = population[tournament_index()]
            parent_b = population[tournament_index()]
            child = list(parent_a)
            if rng.random() < crossover_probability:
                child = [
                    parent_a[i] if rng.random() < 0.5 else parent_b[i]
                    for i in range(problem.n_tasks)
                ]
            for index in range(problem.n_tasks):
                if rng.random() < mutation_probability:
                    child[index] = 1 - child[index]

            repaired_child = _repair_to_feasible(problem, child, rng)
            child_evaluation = state.evaluate(repaired_child)
            next_population.append(repaired_child)
            next_scores.append(child_evaluation)

            if len(next_population) >= population_size:
                break

        # Keep the population size stable, even when the last budget tranche is partial.
        population = next_population
        scores = next_scores
        if not population:
            break

    return state.solution(started_at)


def binary_particle_swarm_optimization(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
    seed: int = 0,
    swarm_size: int = 30,
    inertia: float = 0.7,
    cognitive: float = 1.5,
    social: float = 1.5,
    velocity_limit: float = 4.0,
) -> Solution:
    """Binary PSO using sigmoid velocities and randomized feasibility repair.

    The first particle is all-software; the remaining particles are randomized
    feasible assignments. A position update uses the standard binary-PSO rule:
    ``P(x_i=1) = sigmoid(v_i)``. Updated positions are repaired before scoring.
    Every position evaluation consumes one unit of the shared budget.
    """
    _validate_budget(max_evaluations)
    if isinstance(swarm_size, bool) or not isinstance(swarm_size, int) or swarm_size < 2:
        raise ValueError("swarm_size must be an integer of at least 2")
    for value, name in ((inertia, "inertia"), (cognitive, "cognitive"), (social, "social")):
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and non-negative")
    if not math.isfinite(velocity_limit) or velocity_limit <= 0:
        raise ValueError("velocity_limit must be finite and positive")

    rng = random.Random(seed)
    started_at = time.perf_counter()
    state = _SearchState(problem, "binary_pso", seed)
    particle_count = min(swarm_size, max_evaluations)
    positions: list[tuple[int, ...]] = [problem.all_software_assignment()]
    positions.extend(
        _random_feasible_assignment(problem, rng) for _ in range(particle_count - 1)
    )
    velocities = [
        [rng.uniform(-1.0, 1.0) for _ in range(problem.n_tasks)]
        for _ in range(particle_count)
    ]
    personal_best_positions: list[tuple[int, ...]] = []
    personal_best_scores: list[Evaluation] = []

    for position in positions:
        score = state.evaluate(position)
        personal_best_positions.append(position)
        personal_best_scores.append(score)

    while state.evaluations < max_evaluations:
        global_best_index = min(
            range(len(personal_best_scores)),
            key=lambda idx: personal_best_scores[idx].objective,
        )
        global_best = personal_best_positions[global_best_index]

        for particle_index in range(particle_count):
            if state.evaluations >= max_evaluations:
                break
            current_position = positions[particle_index]
            updated_velocity: list[float] = []
            updated_position: list[int] = []
            for dimension in range(problem.n_tasks):
                r1 = rng.random()
                r2 = rng.random()
                velocity = (
                    inertia * velocities[particle_index][dimension]
                    + cognitive
                    * r1
                    * (
                        personal_best_positions[particle_index][dimension]
                        - current_position[dimension]
                    )
                    + social * r2 * (global_best[dimension] - current_position[dimension])
                )
                velocity = max(-velocity_limit, min(velocity_limit, velocity))
                if velocity >= 0.0:
                    probability = 1.0 / (1.0 + math.exp(-velocity))
                else:
                    exp_velocity = math.exp(velocity)
                    probability = exp_velocity / (1.0 + exp_velocity)
                updated_velocity.append(velocity)
                updated_position.append(1 if rng.random() < probability else 0)

            candidate = _repair_to_feasible(problem, updated_position, rng)
            candidate_score = state.evaluate(candidate)
            velocities[particle_index] = updated_velocity
            positions[particle_index] = candidate
            if candidate_score.feasible and (
                candidate_score.objective
                < personal_best_scores[particle_index].objective - 1e-12
            ):
                personal_best_positions[particle_index] = candidate
                personal_best_scores[particle_index] = candidate_score

    return state.solution(started_at)
