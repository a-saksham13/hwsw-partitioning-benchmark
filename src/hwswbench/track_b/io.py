"""Stable JSON I/O for frozen Track B instances and schedules."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .model import (
    MODEL_VERSION,
    SCHEMA_VERSION,
    TrackBEdge,
    TrackBProblem,
    TrackBSchedule,
    TrackBScheduleEntry,
    TrackBTask,
)


def problem_to_dict(
    problem: TrackBProblem,
    metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "model_version": MODEL_VERSION,
        "track": "B",
        "metadata": dict(metadata or {}),
        "problem": {
            "name": problem.name,
            "fpga_area_capacity": problem.fpga_area_capacity,
            "tasks": [
                {
                    "task_id": task.task_id,
                    "cpu_time": task.cpu_time,
                    "fpga_time": task.fpga_time,
                    "fpga_area": task.fpga_area,
                }
                for task in problem.tasks
            ],
            "edges": [
                {"src": edge.src, "dst": edge.dst, "transfer_time": edge.transfer_time}
                for edge in problem.edges
            ],
        },
    }


def save_track_b_problem_json(
    problem: TrackBProblem,
    path: str | Path,
    metadata: Mapping[str, Any] | None = None,
) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(problem_to_dict(problem, metadata), indent=2, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )


def load_track_b_problem_json(path: str | Path) -> tuple[TrackBProblem, dict[str, Any]]:
    source = Path(path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unsupported Track B schema version: {payload.get('schema_version')!r}")
    if payload.get("model_version") != MODEL_VERSION or payload.get("track") != "B":
        raise ValueError("instance is not compatible with the Track B v1.0 evaluator")
    try:
        raw = payload["problem"]
        problem = TrackBProblem(
            name=raw["name"],
            tasks=tuple(TrackBTask(**item) for item in raw["tasks"]),
            edges=tuple(TrackBEdge(**item) for item in raw["edges"]),
            fpga_area_capacity=raw["fpga_area_capacity"],
        )
    except (KeyError, TypeError) as exc:
        raise ValueError(f"malformed Track B instance: {source}") from exc
    metadata = payload.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("Track B metadata must be a JSON object")
    return problem, metadata


def schedule_to_dict(schedule: TrackBSchedule) -> dict[str, Any]:
    return {
        "instance_id": schedule.instance_id,
        "entries": [
            {"task_id": entry.task_id, "mode": entry.mode, "start": entry.start}
            for entry in schedule.entries
        ],
    }


def schedule_from_dict(payload: Mapping[str, Any]) -> TrackBSchedule:
    try:
        return TrackBSchedule(
            instance_id=str(payload["instance_id"]),
            entries=tuple(TrackBScheduleEntry(**item) for item in payload["entries"]),
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("malformed Track B schedule record") from exc
