"""Optional mixed-integer linear programming baseline using SciPy/HiGHS."""

from __future__ import annotations

import math
import time

from .algorithms import Solution
from .model import PartitioningProblem


def milp_partitioning(
    problem: PartitioningProblem,
    time_limit_seconds: float | None = None,
    relative_mip_gap: float = 0.0,
    presolve: bool = True,
) -> Solution:
    """Solve the Track A model as a binary MILP using ``scipy.optimize.milp``.

    Binary variables are ``x_i`` for task assignments (1 = hardware) and
    ``y_e`` for edge cuts. For each edge ``(i, j)``, constraints enforce
    ``y_e >= x_i - x_j`` and ``y_e >= x_j - x_i``. Since edge costs are
    non-negative and the objective minimizes them, ``y_e`` represents the
    HW/SW boundary indicator. A single final call to the canonical evaluator
    independently validates the returned assignment.

    SciPy is an optional dependency: install with ``pip install -e '.[ilp]'``.
    ``Solution.optimality_proven`` is True only when HiGHS reports optimality.
    The single canonical evaluation recorded in ``Solution.evaluations`` is a
    post-solve verification call, not a count of the internal MIP search work.
    """
    if time_limit_seconds is not None:
        if not math.isfinite(time_limit_seconds) or time_limit_seconds <= 0:
            raise ValueError("time_limit_seconds must be finite and positive")
    if not math.isfinite(relative_mip_gap) or relative_mip_gap < 0:
        raise ValueError("relative_mip_gap must be finite and non-negative")

    try:
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, milp
        from scipy.sparse import coo_matrix
    except ImportError as error:  # pragma: no cover - depends on optional environment
        raise ImportError(
            "MILP solving requires SciPy; install it with `pip install -e '.[ilp]'`."
        ) from error

    started_at = time.perf_counter()
    n_tasks = problem.n_tasks
    n_edges = len(problem.edges)
    n_variables = n_tasks + n_edges
    task_index = {task_id: index for index, task_id in enumerate(problem.task_ids)}

    objective = np.zeros(n_variables, dtype=float)
    for index, task in enumerate(problem.tasks):
        objective[index] = task.hw_time - task.sw_time
    for edge_index, edge in enumerate(problem.edges):
        objective[n_tasks + edge_index] = edge.comm_cost

    # Row 0: hardware-area capacity. Every remaining pair of rows models
    # the two inequalities needed for y_e >= abs(x_src - x_dst).
    rows: list[int] = []
    cols: list[int] = []
    values: list[float] = []
    upper_bounds: list[float] = [problem.hw_area_limit]
    lower_bounds: list[float] = [-np.inf]

    for task_idx, task in enumerate(problem.tasks):
        if task.hw_area != 0:
            rows.append(0)
            cols.append(task_idx)
            values.append(task.hw_area)

    row_index = 1
    for edge_index, edge in enumerate(problem.edges):
        src_idx = task_index[edge.src]
        dst_idx = task_index[edge.dst]
        cut_idx = n_tasks + edge_index

        # x_src - x_dst - y_e <= 0
        rows.extend((row_index, row_index, row_index))
        cols.extend((src_idx, dst_idx, cut_idx))
        values.extend((1.0, -1.0, -1.0))
        lower_bounds.append(-np.inf)
        upper_bounds.append(0.0)
        row_index += 1

        # x_dst - x_src - y_e <= 0
        rows.extend((row_index, row_index, row_index))
        cols.extend((dst_idx, src_idx, cut_idx))
        values.extend((1.0, -1.0, -1.0))
        lower_bounds.append(-np.inf)
        upper_bounds.append(0.0)
        row_index += 1

    matrix = coo_matrix(
        (values, (rows, cols)), shape=(row_index, n_variables), dtype=float
    ).tocsr()
    constraints = LinearConstraint(
        matrix,
        np.asarray(lower_bounds, dtype=float),
        np.asarray(upper_bounds, dtype=float),
    )
    options: dict[str, float | bool] = {
        "disp": False,
        "presolve": presolve,
        "mip_rel_gap": relative_mip_gap,
    }
    if time_limit_seconds is not None:
        options["time_limit"] = time_limit_seconds

    result = milp(
        c=objective,
        integrality=np.ones(n_variables, dtype=int),
        bounds=Bounds(np.zeros(n_variables), np.ones(n_variables)),
        constraints=constraints,
        options=options,
    )
    elapsed = time.perf_counter() - started_at

    if result.x is None:
        raise RuntimeError(
            f"MILP solver returned no incumbent (status={result.status}): {result.message}"
        )

    assignment = tuple(int(value >= 0.5) for value in result.x[:n_tasks])
    evaluation = problem.evaluate(assignment)
    if not evaluation.feasible:
        raise RuntimeError(
            "MILP solver returned an assignment that fails the canonical feasibility check"
        )

    mip_gap_value = getattr(result, "mip_gap", None)
    if mip_gap_value is not None and not math.isfinite(float(mip_gap_value)):
        mip_gap_value = None
    return Solution(
        algorithm="milp_highs",
        assignment=assignment,
        evaluation=evaluation,
        runtime_seconds=elapsed,
        evaluations=1,
        feasible_evaluations=1,
        optimality_proven=(result.status == 0 and relative_mip_gap == 0.0),
        solver_message=str(result.message),
        mip_gap=(float(mip_gap_value) if mip_gap_value is not None else None),
    )
