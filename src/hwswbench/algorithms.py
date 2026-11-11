"""Initial reference algorithms for the v0.1 benchmark."""

from __future__ import annotations

from dataclasses import dataclass
import itertools
import time

from .model import Evaluation, PartitioningProblem


@dataclass(frozen=True, slots=True)
class Solution:
    algorithm: str
    assignment: tuple[int, ...]
    evaluation: Evaluation
    runtime_seconds: float
    evaluations: int
    seed: int | None = None
    best_objective_history: tuple[float, ...] = ()
    feasible_evaluations: int = 0
    optimality_proven: bool | None = None
    solver_message: str | None = None
    mip_gap: float | None = None


def exact_enumeration(
    problem: PartitioningProblem,
    max_tasks: int = 24,
) -> Solution:
    """Find the proven optimum by enumerating every binary assignment.

    This is deliberately limited to small instances. The returned optimum is
    exact because every possible assignment is checked with the canonical
    evaluator. If no feasible assignment exists, an error is raised; in this
    model all-software is feasible whenever the area limit is non-negative.
    """
    if problem.n_tasks > max_tasks:
        raise ValueError(
            f"exact enumeration is limited to {max_tasks} tasks; got {problem.n_tasks}"
        )

    start = time.perf_counter()
    best_assignment: tuple[int, ...] | None = None
    best_evaluation: Evaluation | None = None
    evaluation_count = 0
    feasible_evaluation_count = 0

    for candidate in itertools.product((0, 1), repeat=problem.n_tasks):
        result = problem.evaluate(candidate)
        evaluation_count += 1
        if not result.feasible:
            continue
        feasible_evaluation_count += 1
        if best_evaluation is None or result.objective < best_evaluation.objective - 1e-12:
            best_assignment = tuple(candidate)
            best_evaluation = result

    elapsed = time.perf_counter() - start
    if best_assignment is None or best_evaluation is None:
        raise RuntimeError("no feasible assignment found")
    return Solution(
        algorithm="exact_enumeration",
        assignment=best_assignment,
        evaluation=best_evaluation,
        runtime_seconds=elapsed,
        evaluations=evaluation_count,
        feasible_evaluations=feasible_evaluation_count,
        optimality_proven=True,
    )


def greedy_improvement(
    problem: PartitioningProblem,
    max_evaluations: int | None = None,
) -> Solution:
    """Deterministic best-improvement search using one-task SW->HW moves.

    Starts with all tasks in software and repeatedly applies the feasible
    single-task move that yields the largest objective reduction. It stops at a
    one-flip local optimum or, when supplied, after ``max_evaluations`` calls
    to the canonical evaluator. A budget-limited run may stop part-way through
    scanning a neighbourhood and must not be described as a local optimum.
    """
    if max_evaluations is not None:
        if isinstance(max_evaluations, bool) or not isinstance(max_evaluations, int):
            raise TypeError("max_evaluations must be an integer or None")
        if max_evaluations < 1:
            raise ValueError("max_evaluations must be at least 1")

    start = time.perf_counter()
    assignment = list(problem.all_software_assignment())
    current = problem.evaluate(assignment)
    evaluation_count = 1
    best_history = [current.objective]

    while max_evaluations is None or evaluation_count < max_evaluations:
        best_index: int | None = None
        best_result: Evaluation | None = None
        best_delta = 0.0
        budget_exhausted = False

        for index, task in enumerate(problem.tasks):
            if assignment[index] == 1:
                continue
            if current.hardware_area + task.hw_area > problem.hw_area_limit + 1e-9:
                continue
            if max_evaluations is not None and evaluation_count >= max_evaluations:
                budget_exhausted = True
                break

            candidate = assignment.copy()
            candidate[index] = 1
            result = problem.evaluate(candidate)
            evaluation_count += 1
            delta = result.objective - current.objective
            if result.feasible and delta < best_delta - 1e-12:
                best_delta = delta
                best_index = index
                best_result = result
            best_history.append(
                min(best_history[-1], result.objective) if result.feasible else best_history[-1]
            )

        if best_index is None or best_result is None:
            break
        assignment[best_index] = 1
        current = best_result
        if budget_exhausted:
            break

    elapsed = time.perf_counter() - start
    return Solution(
        algorithm="greedy_improvement",
        assignment=tuple(assignment),
        evaluation=current,
        runtime_seconds=elapsed,
        evaluations=evaluation_count,
        best_objective_history=tuple(best_history),
        feasible_evaluations=evaluation_count,
    )

