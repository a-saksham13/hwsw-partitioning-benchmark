"""Shared serial schedule generation scheme (SSGS) for Track B."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from .model import CPU, FPGA, TIME_TOLERANCE, TrackBProblem, TrackBSchedule, TrackBScheduleEntry


def _earliest_cpu_slot(
    earliest: float,
    duration: float,
    scheduled: list[tuple[float, float, str]],
) -> float:
    candidate = earliest
    intervals = sorted(scheduled)
    while True:
        conflict = next(
            (
                item
                for item in intervals
                if candidate < item[1] - TIME_TOLERANCE
                and candidate + duration > item[0] + TIME_TOLERANCE
            ),
            None,
        )
        if conflict is None:
            return candidate
        candidate = conflict[1]


def _earliest_fpga_slot(
    problem: TrackBProblem,
    task_area: float,
    earliest: float,
    duration: float,
    scheduled: list[tuple[float, float, str, float]],
) -> float:
    candidate = earliest
    while True:
        end = candidate + duration
        points = {candidate, end}
        for start, finish, _, _ in scheduled:
            if candidate < start < end:
                points.add(start)
            if candidate < finish < end:
                points.add(finish)
        ordered = sorted(points)
        blocking_finish: float | None = None
        for left, right in zip(ordered, ordered[1:]):
            if right <= left + TIME_TOLERANCE:
                continue
            midpoint = (left + right) / 2.0
            active = [item for item in scheduled if item[0] <= midpoint < item[1]]
            active_area = sum(item[3] for item in active)
            if active_area + task_area > problem.fpga_area_capacity + TIME_TOLERANCE:
                possible_finishes = [
                    item[1] for item in active if item[1] > candidate + TIME_TOLERANCE
                ]
                if not possible_finishes:
                    raise RuntimeError("FPGA slot search cannot advance despite an area conflict")
                blocking_finish = min(possible_finishes)
                break
        if blocking_finish is None:
            return candidate
        candidate = blocking_finish


class ScheduleBuilder:
    """Incremental shared decoder used by constructive and search algorithms.

    Tasks must be placed only after all predecessors have been placed. CPU and
    FPGA reservations use exactly the same earliest-slot rules as the canonical
    serial schedule generation scheme.
    """

    def __init__(self, problem: TrackBProblem) -> None:
        self.problem = problem
        self._predecessors = problem.predecessors
        self._task_map = problem.task_by_id
        self.placed: dict[str, tuple[str, float, float]] = {}
        self._cpu_intervals: list[tuple[float, float, str]] = []
        self._fpga_intervals: list[tuple[float, float, str, float]] = []
        self._entries: list[TrackBScheduleEntry] = []

    @property
    def ready_tasks(self) -> tuple[str, ...]:
        return tuple(
            task_id
            for task_id in self.problem.task_ids
            if task_id not in self.placed
            and all(edge.src in self.placed for edge in self._predecessors[task_id])
        )

    def earliest_start(self, task_id: str, mode: str) -> float:
        if task_id in self.placed:
            raise ValueError(f"task {task_id!r} has already been placed")
        if mode not in (CPU, FPGA):
            raise ValueError(f"mode must be one of {(CPU, FPGA)}")
        task = self._task_map[task_id]
        edges = self._predecessors[task_id]
        missing = [edge.src for edge in edges if edge.src not in self.placed]
        if missing:
            raise ValueError(f"task {task_id!r} is not ready; predecessors not placed: {missing}")
        earliest = 0.0
        for edge in edges:
            pred_mode, _, pred_finish = self.placed[edge.src]
            earliest = max(
                earliest,
                pred_finish + self.problem.transfer_lag(edge, pred_mode, mode),
            )
        duration = task.duration(mode)
        if mode == CPU:
            return _earliest_cpu_slot(earliest, duration, self._cpu_intervals)
        return _earliest_fpga_slot(
            self.problem, task.fpga_area, earliest, duration, self._fpga_intervals
        )

    def place(self, task_id: str, mode: str) -> TrackBScheduleEntry:
        task = self._task_map[task_id]
        start = self.earliest_start(task_id, mode)
        finish = start + task.duration(mode)
        self.placed[task_id] = (mode, start, finish)
        entry = TrackBScheduleEntry(task_id=task_id, mode=mode, start=start)
        self._entries.append(entry)
        if mode == CPU:
            self._cpu_intervals.append((start, finish, task_id))
        else:
            self._fpga_intervals.append((start, finish, task_id, task.fpga_area))
        return entry

    def build(self) -> TrackBSchedule:
        if len(self.placed) != self.problem.n_tasks:
            missing = sorted(set(self.problem.task_ids) - set(self.placed))
            raise ValueError(f"cannot build complete schedule; unplaced tasks: {missing}")
        return TrackBSchedule(instance_id=self.problem.name, entries=tuple(self._entries))


def serial_schedule_generation(
    problem: TrackBProblem,
    mode_assignment: Mapping[str, str],
    priority_order: Sequence[str],
) -> TrackBSchedule:
    """Decode a complete mode assignment and topological priority list."""
    if set(mode_assignment) != set(problem.task_ids):
        raise ValueError("mode_assignment must contain exactly one mode for every task")
    if any(mode not in (CPU, FPGA) for mode in mode_assignment.values()):
        raise ValueError(f"all modes must be one of {(CPU, FPGA)}")
    if len(priority_order) != problem.n_tasks or set(priority_order) != set(problem.task_ids):
        raise ValueError("priority_order must contain every task exactly once")

    builder = ScheduleBuilder(problem)
    for task_id in priority_order:
        if task_id not in builder.ready_tasks:
            raise ValueError(
                f"priority_order is not topological; {task_id} is not ready after "
                f"{len(builder.placed)} placements"
            )
        builder.place(task_id, mode_assignment[task_id])
    return builder.build()
