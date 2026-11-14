"""Exhaustive exact reference solver for small Track B instances.

The solver enumerates every binary CPU/FPGA mode assignment and every
precedence-feasible topological priority order. For each pair it applies the
serial schedule generation scheme (SSGS), placing each activity at its earliest
resource-feasible start. Enumerating all topological priority lists spans the
active schedules for this renewable-resource model; thus the minimum is exact
within Track B v1.0, subject to exhaustive completion.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Iterator

from .evaluate import evaluate_schedule
from .model import CPU, FPGA, TrackBProblem, TrackBSchedule
from .sgs import serial_schedule_generation


@dataclass(frozen=True, slots=True)
class TrackBExactResult:
    instance_id: str
    makespan: float
    schedule: TrackBSchedule
    mode_assignments_examined: int
    topological_orders: int
    schedules_evaluated: int
    optimality_proven: bool


def iter_topological_orders(problem: TrackBProblem) -> Iterator[tuple[str, ...]]:
    """Yield every topological ordering once, in deterministic task-ID order."""
    predecessors = problem.predecessors
    successors = problem.successors
    task_ids = tuple(sorted(problem.task_ids))

    def visit(prefix: tuple[str, ...], remaining: frozenset[str]):
        if not remaining:
            yield prefix
            return
        eligible = [
            task_id
            for task_id in task_ids
            if task_id in remaining
            and all(edge.src in prefix for edge in predecessors[task_id])
        ]
        for task_id in eligible:
            yield from visit(prefix + (task_id,), remaining - {task_id})

    yield from visit((), frozenset(task_ids))


def exact_track_b_reference(
    problem: TrackBProblem,
    *,
    max_tasks: int = 8,
    max_schedules: int | None = None,
) -> TrackBExactResult:
    """Return the exact makespan and one optimal schedule for a small instance.

    ``max_schedules`` is a safety limit. If it is reached before exhaustive
    enumeration completes, the function raises rather than reporting an
    unproven incumbent as an exact result.
    """
    if problem.n_tasks > max_tasks:
        raise ValueError(
            f"exact Track B solver is limited to {max_tasks} tasks; got {problem.n_tasks}"
        )

    orders = tuple(iter_topological_orders(problem))
    if not orders:
        raise RuntimeError("no topological ordering found for validated DAG")

    task_ids = problem.task_ids
    best_makespan = float("inf")
    best_schedule: TrackBSchedule | None = None
    examined_assignments = 0
    evaluated = 0

    for bits in product((CPU, FPGA), repeat=problem.n_tasks):
        # A mode assignment may contain more total FPGA area than capacity: the
        # selected FPGA tasks can execute sequentially. Capacity is a concurrent
        # resource constraint, so feasibility is enforced by the SSGS/evaluator.
        assignment = dict(zip(task_ids, bits))
        examined_assignments += 1
        for order in orders:
            evaluated += 1
            if max_schedules is not None and evaluated > max_schedules:
                raise RuntimeError(
                    f"exact reference safety limit {max_schedules} reached; "
                    "optimality has not been proven"
                )
            schedule = serial_schedule_generation(problem, assignment, order)
            evaluation = evaluate_schedule(problem, schedule)
            if not evaluation.feasible or evaluation.makespan is None:
                raise RuntimeError(
                    "serial schedule generator produced an infeasible schedule: "
                    + "; ".join(evaluation.violations)
                )
            if evaluation.makespan < best_makespan - 1e-9:
                best_makespan = evaluation.makespan
                best_schedule = schedule

    if best_schedule is None:
        raise RuntimeError("exact Track B enumeration found no feasible schedule")
    return TrackBExactResult(
        instance_id=problem.name,
        makespan=best_makespan,
        schedule=best_schedule,
        mode_assignments_examined=examined_assignments,
        topological_orders=len(orders),
        schedules_evaluated=evaluated,
        optimality_proven=True,
    )
