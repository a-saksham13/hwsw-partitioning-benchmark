"""Core problem representation and the single source of truth for evaluation."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence


@dataclass(frozen=True, slots=True)
class Task:
    """One application task with software and hardware cost estimates."""

    task_id: str
    sw_time: float
    hw_time: float
    hw_area: float

    def __post_init__(self) -> None:
        if not self.task_id:
            raise ValueError("task_id must be a non-empty string")
        for field_name in ("sw_time", "hw_time", "hw_area"):
            value = getattr(self, field_name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{field_name} must be finite and non-negative")


@dataclass(frozen=True, slots=True)
class Edge:
    """Directed task dependency with a symmetric HW/SW boundary penalty."""

    src: str
    dst: str
    comm_cost: float

    def __post_init__(self) -> None:
        if not self.src or not self.dst:
            raise ValueError("edge endpoints must be non-empty task IDs")
        if self.src == self.dst:
            raise ValueError("self-edges are not allowed")
        if not math.isfinite(self.comm_cost) or self.comm_cost < 0:
            raise ValueError("comm_cost must be finite and non-negative")


@dataclass(frozen=True, slots=True)
class Evaluation:
    """Objective decomposition and feasibility for one assignment."""

    objective: float
    execution_cost: float
    communication_cost: float
    hardware_area: float
    feasible: bool


@dataclass(frozen=True, slots=True)
class PartitioningProblem:
    """Area-constrained additive-cost HW/SW partitioning problem.

    Assignments use the task order in ``tasks``: 0 = software, 1 = hardware.
    The objective is the sum of selected task costs plus communication penalties
    for edges whose endpoints are assigned to different platforms.
    """

    name: str
    tasks: tuple[Task, ...]
    edges: tuple[Edge, ...]
    hw_area_limit: float

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("problem name must be non-empty")
        if not self.tasks:
            raise ValueError("a problem must contain at least one task")
        if not math.isfinite(self.hw_area_limit) or self.hw_area_limit < 0:
            raise ValueError("hw_area_limit must be finite and non-negative")

        task_ids = [task.task_id for task in self.tasks]
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("task IDs must be unique")
        known_ids = set(task_ids)

        seen_edges: set[tuple[str, str]] = set()
        adjacency: dict[str, list[str]] = {task_id: [] for task_id in task_ids}
        indegree = {task_id: 0 for task_id in task_ids}
        for edge in self.edges:
            if edge.src not in known_ids or edge.dst not in known_ids:
                raise ValueError(f"edge {edge.src!r}->{edge.dst!r} references an unknown task")
            edge_key = (edge.src, edge.dst)
            if edge_key in seen_edges:
                raise ValueError(f"duplicate edge: {edge.src!r}->{edge.dst!r}")
            seen_edges.add(edge_key)
            adjacency[edge.src].append(edge.dst)
            indegree[edge.dst] += 1

        # Kahn's algorithm: the input is required to be a DAG.
        ready = [task_id for task_id in task_ids if indegree[task_id] == 0]
        visited = 0
        while ready:
            current = ready.pop()
            visited += 1
            for successor in adjacency[current]:
                indegree[successor] -= 1
                if indegree[successor] == 0:
                    ready.append(successor)
        if visited != len(task_ids):
            raise ValueError("task graph must be acyclic")

    @property
    def task_ids(self) -> tuple[str, ...]:
        return tuple(task.task_id for task in self.tasks)

    @property
    def n_tasks(self) -> int:
        return len(self.tasks)

    def evaluate(self, assignment: Sequence[int]) -> Evaluation:
        """Evaluate an assignment using the benchmark's canonical objective.

        Args:
            assignment: Binary sequence in exactly the same order as ``tasks``.

        Returns:
            Objective decomposition and whether the hardware-area constraint holds.

        Raises:
            ValueError: if assignment length or values are invalid.
        """
        if len(assignment) != self.n_tasks:
            raise ValueError(
                f"assignment length {len(assignment)} does not match {self.n_tasks} tasks"
            )
        if any(value not in (0, 1, False, True) for value in assignment):
            raise ValueError("assignment values must be binary: 0 (software) or 1 (hardware)")

        mapping = {task_id: int(value) for task_id, value in zip(self.task_ids, assignment)}
        execution_cost = 0.0
        hardware_area = 0.0
        for task, is_hardware in zip(self.tasks, assignment):
            if is_hardware:
                execution_cost += task.hw_time
                hardware_area += task.hw_area
            else:
                execution_cost += task.sw_time

        communication_cost = sum(
            edge.comm_cost
            for edge in self.edges
            if mapping[edge.src] != mapping[edge.dst]
        )
        objective = execution_cost + communication_cost
        feasible = hardware_area <= self.hw_area_limit + 1e-9
        return Evaluation(
            objective=objective,
            execution_cost=execution_cost,
            communication_cost=communication_cost,
            hardware_area=hardware_area,
            feasible=feasible,
        )

    def all_software_assignment(self) -> tuple[int, ...]:
        """Return the always-area-feasible all-software assignment."""
        return (0,) * self.n_tasks
