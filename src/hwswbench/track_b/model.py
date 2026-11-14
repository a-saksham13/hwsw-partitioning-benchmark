"""Track B: scheduling-aware HW/SW partitioning model.

Architecture: one non-preemptive CPU core and one FPGA fabric with a shared
area capacity. Tasks are mapped statically to CPU or FPGA. Cross-domain DAG
edges add a fixed precedence-transfer delay; the communication fabric itself
is not separately capacity-constrained in Track B v1.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable


CPU = "cpu"
FPGA = "fpga"
VALID_MODES = (CPU, FPGA)
MODEL_VERSION = "track-b-v1.0"
SCHEMA_VERSION = 1
TIME_TOLERANCE = 1e-9


@dataclass(frozen=True, slots=True)
class TrackBTask:
    task_id: str
    cpu_time: float
    fpga_time: float
    fpga_area: float

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_id must be a non-empty string")
        for field_name in ("cpu_time", "fpga_time", "fpga_area"):
            value = getattr(self, field_name)
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{field_name} must be finite and strictly positive")

    def duration(self, mode: str) -> float:
        if mode == CPU:
            return float(self.cpu_time)
        if mode == FPGA:
            return float(self.fpga_time)
        raise ValueError(f"mode must be one of {VALID_MODES}, got {mode!r}")


@dataclass(frozen=True, slots=True)
class TrackBEdge:
    src: str
    dst: str
    transfer_time: float

    def __post_init__(self) -> None:
        if not self.src or not self.dst:
            raise ValueError("edge endpoints must be non-empty task IDs")
        if self.src == self.dst:
            raise ValueError("self-edges are not allowed")
        if not math.isfinite(self.transfer_time) or self.transfer_time < 0:
            raise ValueError("transfer_time must be finite and non-negative")


@dataclass(frozen=True, slots=True)
class TrackBProblem:
    name: str
    tasks: tuple[TrackBTask, ...]
    edges: tuple[TrackBEdge, ...]
    fpga_area_capacity: float
    metadata: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("problem name must be non-empty")
        if not self.tasks:
            raise ValueError("a Track B problem must contain at least one task")
        if not math.isfinite(self.fpga_area_capacity) or self.fpga_area_capacity <= 0:
            raise ValueError("fpga_area_capacity must be finite and strictly positive")

        ids = [task.task_id for task in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("task IDs must be unique")
        known = set(ids)
        adjacency: dict[str, list[str]] = {task_id: [] for task_id in ids}
        indegree = {task_id: 0 for task_id in ids}
        seen: set[tuple[str, str]] = set()
        for edge in self.edges:
            if edge.src not in known or edge.dst not in known:
                raise ValueError(f"edge {edge.src!r}->{edge.dst!r} references an unknown task")
            key = (edge.src, edge.dst)
            if key in seen:
                raise ValueError(f"duplicate edge {edge.src!r}->{edge.dst!r}")
            seen.add(key)
            adjacency[edge.src].append(edge.dst)
            indegree[edge.dst] += 1

        ready = [task_id for task_id in ids if indegree[task_id] == 0]
        visited = 0
        while ready:
            current = ready.pop()
            visited += 1
            for successor in adjacency[current]:
                indegree[successor] -= 1
                if indegree[successor] == 0:
                    ready.append(successor)
        if visited != len(ids):
            raise ValueError("Track B task graph must be acyclic")

        if any(task.fpga_area > self.fpga_area_capacity + TIME_TOLERANCE for task in self.tasks):
            raise ValueError("every task's FPGA area must fit individually within FPGA capacity")

    @property
    def task_ids(self) -> tuple[str, ...]:
        return tuple(task.task_id for task in self.tasks)

    @property
    def n_tasks(self) -> int:
        return len(self.tasks)

    @property
    def task_by_id(self) -> dict[str, TrackBTask]:
        return {task.task_id: task for task in self.tasks}

    @property
    def predecessors(self) -> dict[str, tuple[TrackBEdge, ...]]:
        result: dict[str, list[TrackBEdge]] = {task_id: [] for task_id in self.task_ids}
        for edge in self.edges:
            result[edge.dst].append(edge)
        return {task_id: tuple(items) for task_id, items in result.items()}

    @property
    def successors(self) -> dict[str, tuple[TrackBEdge, ...]]:
        result: dict[str, list[TrackBEdge]] = {task_id: [] for task_id in self.task_ids}
        for edge in self.edges:
            result[edge.src].append(edge)
        return {task_id: tuple(items) for task_id, items in result.items()}

    def transfer_lag(self, edge: TrackBEdge, src_mode: str, dst_mode: str) -> float:
        """Return the fixed edge transfer delay for a cross-domain dependency."""
        return edge.transfer_time if src_mode != dst_mode else 0.0


@dataclass(frozen=True, slots=True)
class TrackBScheduleEntry:
    task_id: str
    mode: str
    start: float

    def __post_init__(self) -> None:
        if not self.task_id:
            raise ValueError("schedule entry task_id must be non-empty")
        if self.mode not in VALID_MODES:
            raise ValueError(f"schedule mode must be one of {VALID_MODES}")
        if not math.isfinite(self.start) or self.start < 0:
            raise ValueError("task start time must be finite and non-negative")


@dataclass(frozen=True, slots=True)
class TrackBSchedule:
    instance_id: str
    entries: tuple[TrackBScheduleEntry, ...]

    def __post_init__(self) -> None:
        if not self.instance_id:
            raise ValueError("schedule instance_id must be non-empty")

    @classmethod
    def from_entries(
        cls,
        instance_id: str,
        entries: Iterable[TrackBScheduleEntry],
    ) -> "TrackBSchedule":
        return cls(instance_id=instance_id, entries=tuple(entries))


@dataclass(frozen=True, slots=True)
class TrackBEvaluation:
    feasible: bool
    makespan: float | None
    cpu_busy_time: float
    fpga_area_time: float
    cross_domain_transfer_time: float
    violations: tuple[str, ...]
    task_times: tuple[tuple[str, str, float, float], ...]


def topological_order(problem: TrackBProblem) -> tuple[str, ...]:
    """Return a deterministic topological ordering (smallest task ID first)."""
    predecessors = problem.predecessors
    successors = problem.successors
    ready = sorted(task_id for task_id, edges in predecessors.items() if not edges)
    order: list[str] = []
    while ready:
        task_id = ready.pop(0)
        order.append(task_id)
        for edge in successors[task_id]:
            if all(parent.src in order for parent in predecessors[edge.dst]):
                if edge.dst not in ready and edge.dst not in order:
                    ready.append(edge.dst)
                    ready.sort()
    if len(order) != len(problem.tasks):
        raise ValueError("task graph is not a DAG")
    return tuple(order)
