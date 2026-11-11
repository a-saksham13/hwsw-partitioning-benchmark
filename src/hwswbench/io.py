"""JSON serialization for freezing benchmark instances."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .model import Edge, PartitioningProblem, Task

SCHEMA_VERSION = 1
MODEL_VERSION = "track-a-v0.1"


def problem_to_dict(
    problem: PartitioningProblem,
    metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert a problem into a stable, JSON-compatible instance record."""
    return {
        "schema_version": SCHEMA_VERSION,
        "model_version": MODEL_VERSION,
        "metadata": dict(metadata or {}),
        "problem": {
            "name": problem.name,
            "hw_area_limit": problem.hw_area_limit,
            "tasks": [
                {
                    "task_id": task.task_id,
                    "sw_time": task.sw_time,
                    "hw_time": task.hw_time,
                    "hw_area": task.hw_area,
                }
                for task in problem.tasks
            ],
            "edges": [
                {"src": edge.src, "dst": edge.dst, "comm_cost": edge.comm_cost}
                for edge in problem.edges
            ],
        },
    }


def save_problem_json(
    problem: PartitioningProblem,
    path: str | Path,
    metadata: Mapping[str, Any] | None = None,
) -> None:
    """Write an instance to JSON, preserving task and edge order."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = problem_to_dict(problem, metadata=metadata)
    with destination.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


def load_problem_json(path: str | Path) -> tuple[PartitioningProblem, dict[str, Any]]:
    """Load and validate a frozen instance, returning problem and metadata."""
    source = Path(path)
    with source.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"unsupported instance schema version: {payload.get('schema_version')!r}"
        )
    if payload.get("model_version") != MODEL_VERSION:
        raise ValueError(
            f"instance model version {payload.get('model_version')!r} "
            f"does not match this evaluator ({MODEL_VERSION!r})"
        )

    raw_problem = payload.get("problem")
    if not isinstance(raw_problem, dict):
        raise ValueError("instance JSON must contain a 'problem' object")
    try:
        tasks = tuple(Task(**record) for record in raw_problem["tasks"])
        edges = tuple(Edge(**record) for record in raw_problem["edges"])
        problem = PartitioningProblem(
            name=raw_problem["name"],
            tasks=tasks,
            edges=edges,
            hw_area_limit=raw_problem["hw_area_limit"],
        )
    except (KeyError, TypeError) as error:
        raise ValueError(f"malformed problem record in {source}") from error

    metadata = payload.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("instance metadata must be a JSON object")
    return problem, metadata
