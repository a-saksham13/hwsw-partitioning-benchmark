"""Seeded synthetic DAG generation for controlled benchmark instances."""

from __future__ import annotations

import math
import random

from .model import Edge, PartitioningProblem, Task


def generate_random_dag(
    n_tasks: int,
    edge_probability: float = 0.15,
    area_capacity_fraction: float = 0.45,
    communication_scale: float = 1.0,
    speedup_range: tuple[float, float] = (0.6, 4.0),
    seed: int = 0,
    name: str | None = None,
) -> PartitioningProblem:
    """Generate a reproducible DAG with heterogeneous HW/SW task costs.

    Node IDs follow a topological order (``t0``, ``t1``, ...); candidate edges
    only go from a lower to a higher index, so cycles cannot be generated.
    The generator is intentionally simple and transparent. It is not intended
    to mimic a specific application workload without further calibration.
    """
    if n_tasks < 1:
        raise ValueError("n_tasks must be at least 1")
    if not math.isfinite(edge_probability) or not 0.0 <= edge_probability <= 1.0:
        raise ValueError("edge_probability must be between 0 and 1")
    if not math.isfinite(area_capacity_fraction) or not 0.0 <= area_capacity_fraction <= 1.0:
        raise ValueError("area_capacity_fraction must be between 0 and 1")
    if not math.isfinite(communication_scale) or communication_scale < 0:
        raise ValueError("communication_scale must be non-negative")
    low_speedup, high_speedup = speedup_range
    if (
        not math.isfinite(low_speedup)
        or not math.isfinite(high_speedup)
        or low_speedup <= 0
        or high_speedup < low_speedup
    ):
        raise ValueError("speedup_range must satisfy 0 < low <= high")

    rng = random.Random(seed)
    tasks: list[Task] = []
    for index in range(n_tasks):
        sw_time = rng.uniform(40.0, 120.0)
        speedup = rng.uniform(low_speedup, high_speedup)
        hw_time = sw_time / speedup
        hw_area = rng.uniform(5.0, 25.0)
        tasks.append(
            Task(
                task_id=f"t{index}",
                sw_time=sw_time,
                hw_time=hw_time,
                hw_area=hw_area,
            )
        )

    edges: list[Edge] = []
    for src_index in range(n_tasks):
        for dst_index in range(src_index + 1, n_tasks):
            if rng.random() < edge_probability:
                base_cost = rng.uniform(2.0, 18.0)
                edges.append(
                    Edge(
                        src=f"t{src_index}",
                        dst=f"t{dst_index}",
                        comm_cost=base_cost * communication_scale,
                    )
                )

    total_hardware_area = sum(task.hw_area for task in tasks)
    area_limit = area_capacity_fraction * total_hardware_area
    problem_name = name or (
        f"synthetic_n{n_tasks}_p{edge_probability:.2f}_a{area_capacity_fraction:.2f}"
        f"_c{communication_scale:.2f}_sp{low_speedup:.2f}-{high_speedup:.2f}_s{seed}"
    )
    return PartitioningProblem(
        name=problem_name,
        tasks=tuple(tasks),
        edges=tuple(edges),
        hw_area_limit=area_limit,
    )
