"""Merge compatible run-level JSONL experiment archives without duplicate runs."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from typing import Any, Sequence


class MergeError(ValueError):
    """Raised when experiment archives cannot be safely combined."""


_COMMON_CONFIG_KEYS = (
    "run_schema_version",
    "budget_mode",
    "suite_manifest_sha256",
    "selected_instance_ids",
    "budgets_objective_evaluations",
    "budgets_cpu_time_seconds",
    "budgets_wall_time_seconds",
    "primary_time_clock",
    "max_evaluations_safety_cap",
    "base_seed",
    "n_runs_per_stochastic_algorithm",
    "n_runs_per_deterministic_algorithm",
    "exclude_instance_ids_file_sha256",
    "excluded_instance_ids",
    "reference_file_sha256",
    "max_convergence_points",
)


def _budget_token(value: Any) -> str:
    """Normalize JSON integer/float budget representations for run identity."""
    try:
        return str(Decimal(str(value)).normalize())
    except (InvalidOperation, ValueError) as error:
        raise MergeError(f"invalid budget value: {value!r}") from error


def merge_run_archives(
    input_paths: Sequence[str | Path],
    output_path: str | Path,
) -> dict[str, Any]:
    """Merge compatible ``run_results.jsonl`` files with strict duplicate checks.

    Each input must be located in a standard experiment output directory that
    also contains ``experiment_metadata.json``. Compatibility is checked using
    the frozen suite hash, selected instance IDs, budgets, seed policy inputs,
    repetition count, exact-reference hash and result schema version. Records
    are streamed to a temporary file so large experiment archives need not be
    held in memory.
    """
    if len(input_paths) < 2:
        raise MergeError("at least two input JSONL archives are required")

    inputs = [Path(path).resolve() for path in input_paths]
    output = Path(output_path).resolve()
    if output in inputs:
        raise MergeError("output path must be different from every input path")
    if output.exists():
        raise MergeError(f"output already exists: {output}")

    metadata_output = output.parent / "merge_metadata.json"
    if metadata_output.exists():
        raise MergeError(f"merge metadata already exists: {metadata_output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_output = output.with_name(output.name + ".tmp")
    temp_metadata = metadata_output.with_name(metadata_output.name + ".tmp")
    if temp_output.exists() or temp_metadata.exists():
        raise MergeError("temporary merge output already exists; inspect or remove it first")

    baseline_config: dict[str, Any] | None = None
    baseline_instances: dict[str, str] | None = None
    seen_run_keys: set[tuple[str, str, str, str, int]] = set()
    input_algorithm_sets: list[set[str]] = []
    total_records = 0

    try:
        with temp_output.open("w", encoding="utf-8", newline="\n") as merged_stream:
            for input_path in inputs:
                if not input_path.is_file():
                    raise MergeError(f"input archive not found: {input_path}")
                metadata_path = input_path.parent / "experiment_metadata.json"
                if not metadata_path.is_file():
                    raise MergeError(f"experiment metadata not found beside {input_path}")
                try:
                    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as error:
                    raise MergeError(f"could not read {metadata_path}: {error}") from error
                if not isinstance(metadata, dict) or metadata.get("status") != "completed":
                    raise MergeError(f"experiment is not marked completed: {metadata_path}")
                config = metadata.get("config")
                if not isinstance(config, dict):
                    raise MergeError(f"experiment config is missing or invalid: {metadata_path}")
                comparable = {key: config.get(key) for key in _COMMON_CONFIG_KEYS}
                comparable["budget_mode"] = config.get("budget_mode", "evaluations")
                if baseline_config is None:
                    baseline_config = comparable
                elif comparable != baseline_config:
                    differences = [
                        key for key in _COMMON_CONFIG_KEYS
                        if comparable.get(key) != baseline_config.get(key)
                    ]
                    raise MergeError(
                        "experiment configurations are not compatible; differing fields: "
                        + ", ".join(differences)
                    )

                metadata_algorithms = config.get("algorithms", [])
                if not isinstance(metadata_algorithms, list):
                    raise MergeError(f"algorithm list is invalid in {metadata_path}")
                input_algorithm_sets.append({str(name) for name in metadata_algorithms})

                instance_fingerprints: dict[str, str] = {}
                current_algorithm_set: set[str] = set()
                expected_count = 0
                with input_path.open("r", encoding="utf-8") as stream:
                    for line_number, raw_line in enumerate(stream, start=1):
                        if not raw_line.strip():
                            continue
                        try:
                            record = json.loads(raw_line)
                        except json.JSONDecodeError as error:
                            raise MergeError(
                                f"invalid JSON at {input_path}:{line_number}: {error}"
                            ) from error
                        if not isinstance(record, dict):
                            raise MergeError(
                                f"record is not a JSON object at {input_path}:{line_number}"
                            )
                        required = (
                            "instance_id", "instance_sha256", "algorithm", "budget", "run_index"
                        )
                        if any(field not in record for field in required):
                            raise MergeError(
                                f"missing run identity field at {input_path}:{line_number}"
                            )
                        instance_id = str(record["instance_id"])
                        instance_hash = str(record["instance_sha256"])
                        previous_hash = instance_fingerprints.get(instance_id)
                        if previous_hash is not None and previous_hash != instance_hash:
                            raise MergeError(
                                f"instance hash varies within {input_path}: {instance_id}"
                            )
                        instance_fingerprints[instance_id] = instance_hash
                        algorithm = str(record["algorithm"])
                        current_algorithm_set.add(algorithm)
                        run_key = (
                            instance_id,
                            algorithm,
                            str(record.get("budget_mode", "evaluations")),
                            _budget_token(record["budget"]),
                            int(record["run_index"]),
                        )
                        if run_key in seen_run_keys:
                            raise MergeError(f"duplicate run record found: {run_key}")
                        seen_run_keys.add(run_key)
                        merged_stream.write(raw_line.rstrip("\r\n") + "\n")
                        expected_count += 1
                        total_records += 1

                declared_count = int(metadata.get("n_run_records", expected_count))
                if expected_count != declared_count:
                    raise MergeError(
                        f"record count mismatch for {input_path}: found {expected_count}, "
                        f"metadata declares {declared_count}"
                    )
                if set(metadata_algorithms) != current_algorithm_set:
                    raise MergeError(
                        f"records and metadata algorithm lists differ for {input_path}"
                    )
                if baseline_instances is None:
                    baseline_instances = instance_fingerprints
                elif instance_fingerprints != baseline_instances:
                    raise MergeError(
                        "input archives do not contain the same frozen instance IDs and hashes"
                    )

        if baseline_config is not None:
            declared_instances = set(baseline_config.get("selected_instance_ids") or [])
            if declared_instances != set(baseline_instances or {}):
                raise MergeError("run records do not match the selected instance IDs in metadata")

        for index, left in enumerate(input_algorithm_sets):
            for right in input_algorithm_sets[index + 1 :]:
                overlap = left.intersection(right)
                if overlap:
                    raise MergeError(
                        "input archives contain overlapping algorithm sets: "
                        + ", ".join(sorted(overlap))
                    )

        summary = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "input_archives": [str(path) for path in inputs],
            "output_archive": str(output),
            "n_input_archives": len(inputs),
            "n_run_records": total_records,
            "algorithms": sorted(set().union(*input_algorithm_sets)),
            "n_instances": len(baseline_instances or {}),
            "compatibility_config": baseline_config,
        }
        temp_metadata.write_text(
            json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        temp_output.replace(output)
        temp_metadata.replace(metadata_output)
        return summary
    except Exception:
        temp_output.unlink(missing_ok=True)
        temp_metadata.unlink(missing_ok=True)
        if output.exists() and not metadata_output.exists():
            output.unlink()
        raise


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Merge compatible HW/SW benchmark run archives without duplicate records"
    )
    parser.add_argument("inputs", nargs="+", help="Input run_results.jsonl file paths")
    parser.add_argument("--output", required=True, help="Destination merged JSONL file")
    args = parser.parse_args()
    result = merge_run_archives(args.inputs, args.output)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
