"""Canonical feasibility checker and makespan evaluator for Track B."""

from __future__ import annotations

from collections import defaultdict
import math

from .model import (
    CPU,
    FPGA,
    TIME_TOLERANCE,
    TrackBEvaluation,
    TrackBProblem,
    TrackBSchedule,
)


def evaluate_schedule(problem: TrackBProblem, schedule: TrackBSchedule) -> TrackBEvaluation:
    """Validate a complete schedule and calculate its end-to-end makespan.

    A feasible schedule must place each task exactly once, obey all DAG
    precedence/transfer lags, avoid overlap on the single CPU core, and keep
    simultaneous FPGA area demand within ``fpga_area_capacity``.
    """
    violations: list[str] = []
    if schedule.instance_id != problem.name:
        violations.append(
            f"schedule instance_id {schedule.instance_id!r} does not match problem {problem.name!r}"
        )

    entries_by_id = defaultdict(list)
    for entry in schedule.entries:
        entries_by_id[entry.task_id].append(entry)
        if entry.task_id not in problem.task_by_id:
            violations.append(f"unknown task in schedule: {entry.task_id}")

    for task_id in problem.task_ids:
        count = len(entries_by_id.get(task_id, ()))
        if count == 0:
            violations.append(f"task {task_id} is missing from schedule")
        elif count > 1:
            violations.append(f"task {task_id} appears {count} times in schedule")

    # We can only compute task end times for known tasks scheduled exactly once.
    mode_by_id: dict[str, str] = {}
    start_by_id: dict[str, float] = {}
    finish_by_id: dict[str, float] = {}
    task_times: list[tuple[str, str, float, float]] = []
    cpu_intervals: list[tuple[float, float, str]] = []
    fpga_intervals: list[tuple[float, float, str, float]] = []
    cpu_busy_time = 0.0
    fpga_area_time = 0.0

    task_map = problem.task_by_id
    for task_id in problem.task_ids:
        task_entries = entries_by_id.get(task_id, ())
        if len(task_entries) != 1:
            continue
        entry = task_entries[0]
        task = task_map[task_id]
        duration = task.duration(entry.mode)
        finish = entry.start + duration
        mode_by_id[task_id] = entry.mode
        start_by_id[task_id] = entry.start
        finish_by_id[task_id] = finish
        task_times.append((task_id, entry.mode, entry.start, finish))
        if entry.mode == CPU:
            cpu_intervals.append((entry.start, finish, task_id))
            cpu_busy_time += duration
        else:
            fpga_intervals.append((entry.start, finish, task_id, task.fpga_area))
            fpga_area_time += duration * task.fpga_area

    # The CPU is a single non-preemptive core.
    cpu_intervals.sort(key=lambda item: (item[0], item[1], item[2]))
    for previous, current in zip(cpu_intervals, cpu_intervals[1:]):
        if current[0] < previous[1] - TIME_TOLERANCE:
            violations.append(
                f"CPU overlap: {previous[2]} [{previous[0]:g},{previous[1]:g}) and "
                f"{current[2]} [{current[0]:g},{current[1]:g})"
            )

    # Sweep FPGA start/end events. End events precede starts at equal times,
    # so touching half-open intervals do not consume area simultaneously.
    events: list[tuple[float, int, str, float]] = []
    for start, finish, task_id, area in fpga_intervals:
        events.append((finish, 0, task_id, -area))
        events.append((start, 1, task_id, area))
    events.sort(key=lambda item: (item[0], item[1], item[2]))
    active_area = 0.0
    active: set[str] = set()
    for time_value, event_type, task_id, delta in events:
        active_area += delta
        if event_type == 0:
            active.discard(task_id)
        else:
            active.add(task_id)
            if active_area > problem.fpga_area_capacity + TIME_TOLERANCE:
                violations.append(
                    f"FPGA area capacity exceeded at t={time_value:g}: "
                    f"active area {active_area:g} > capacity {problem.fpga_area_capacity:g}"
                )
                # One diagnostic is enough; continue to collect precedence violations.
                break

    for edge in problem.edges:
        if edge.src not in finish_by_id or edge.dst not in start_by_id:
            continue
        lag = problem.transfer_lag(edge, mode_by_id[edge.src], mode_by_id[edge.dst])
        required = finish_by_id[edge.src] + lag
        if start_by_id[edge.dst] < required - TIME_TOLERANCE:
            violations.append(
                f"precedence violation {edge.src}->{edge.dst}: destination starts "
                f"at {start_by_id[edge.dst]:g}, required >= {required:g}"
            )

    cross_domain_transfer_time = sum(
        problem.transfer_lag(edge, mode_by_id[edge.src], mode_by_id[edge.dst])
        for edge in problem.edges
        if edge.src in mode_by_id and edge.dst in mode_by_id
    )
    makespan = max(finish_by_id.values()) if len(finish_by_id) == len(problem.tasks) else None
    return TrackBEvaluation(
        feasible=not violations,
        makespan=makespan,
        cpu_busy_time=cpu_busy_time,
        fpga_area_time=fpga_area_time,
        cross_domain_transfer_time=cross_domain_transfer_time,
        violations=tuple(violations),
        task_times=tuple(sorted(task_times)),
    )
