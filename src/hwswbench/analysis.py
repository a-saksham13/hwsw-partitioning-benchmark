"""Post-hoc aggregation of raw benchmark run records."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .experiment import _group_records


SCALAR_FIELDS = [
    "status", "instance_id", "instance_sha256", "n_tasks", "n_edges",
    "graph_family", "communication_profile", "area_profile", "replicate",
    "algorithm", "algorithm_kind", "budget", "budget_mode", "budget_unit", "budget_value",
    "record_schema_version", "run_index", "seed",
    "run_order_index", "objective", "execution_cost", "communication_cost",
    "hardware_area", "hardware_area_limit", "feasible", "evaluations_used",
    "canonical_validation_calls", "budget_utilization", "feasible_evaluations",
    "candidate_feasibility_rate", "runtime_seconds", "cpu_time_seconds",
    "cpu_time_budget_seconds", "cpu_time_utilization", "cpu_time_overshoot_seconds",
    "initialization_fallback_used",
    "stop_reason", "time_to_1pct_cpu_seconds", "time_to_0_5pct_cpu_seconds",
    "time_to_0_1pct_cpu_seconds", "time_to_optimum_cpu_seconds",
    "convergence_timing",
    "time_to_1pct_wall_seconds", "time_to_0_5pct_wall_seconds",
    "time_to_0_1pct_wall_seconds", "time_to_optimum_wall_seconds",
    "reference_objective", "optimality_gap_percent", "reached_proven_optimum",
    "assignment_bits", "error_type", "error_message",
]


def load_run_records(path: str | Path) -> list[dict[str, Any]]:
    """Read JSONL run records and reject malformed or empty archives."""
    source = Path(path)
    records: list[dict[str, Any]] = []
    with source.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"invalid JSON on line {line_number} of {source}") from error
            if not isinstance(record, dict) or "status" not in record:
                raise ValueError(f"invalid run record on line {line_number} of {source}")
            records.append(record)
    if not records:
        raise ValueError(f"no run records found in {source}")
    return records


def _write_csv(path: Path, records: Sequence[Mapping[str, Any]]) -> None:
    if not records:
        return
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def summarize_results(
    run_results_path: str | Path,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Regenerate scalar CSV and summary tables from an immutable JSONL archive."""
    records = load_run_records(run_results_path)
    destination = Path(output_dir) if output_dir is not None else Path(run_results_path).parent
    destination.mkdir(parents=True, exist_ok=True)

    flattened = [
        {field: record.get(field) for field in SCALAR_FIELDS}
        for record in records
    ]
    instance_summaries = _group_records(
        records, ("instance_id", "algorithm", "budget_mode", "budget")
    )
    category_summaries = _group_records(
        records,
        (
            "algorithm", "budget_mode", "budget", "graph_family", "n_tasks",
            "communication_profile", "area_profile",
        ),
    )
    _write_csv(destination / "run_results.csv", flattened)
    _write_csv(destination / "summary_by_instance.csv", instance_summaries)
    _write_csv(destination / "summary_by_category.csv", category_summaries)
    return {
        "n_run_records": len(records),
        "n_successful": sum(record.get("status") == "success" for record in records),
        "n_failed": sum(record.get("status") != "success" for record in records),
        "n_instance_algorithm_budget_groups": len(instance_summaries),
        "n_category_groups": len(category_summaries),
        "output_dir": str(destination.resolve()),
    }
