"""Descriptive and cluster-aware analysis for CPU-time- and wall-time-limited runs."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any, Mapping, Sequence


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _write_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _read_records(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    budget_modes: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"invalid JSON on line {line_number}: {error}") from error
            if not isinstance(record, dict):
                raise ValueError(f"record on line {line_number} is not an object")
            mode = record.get("budget_mode")
            if mode not in {"cpu_time", "wall_time"}:
                raise ValueError(
                    f"record on line {line_number} is not a CPU-time or wall-time run"
                )
            budget_modes.add(str(mode))
            rows.append(record)
    if not rows:
        raise ValueError(f"no time-budgeted run records found in {path}")
    if len(budget_modes) != 1:
        raise ValueError("analysis input must contain exactly one primary time-budget mode")
    return rows


def _cluster_id(record: Mapping[str, Any]) -> str:
    return (
        f"{record.get('graph_family')}|n{int(record.get('n_tasks', 0)):03d}|"
        f"r{int(record.get('replicate', 0)):02d}"
    )


def _holm_adjust(p_values: Sequence[float | None]) -> list[float | None]:
    indexed = [(index, value) for index, value in enumerate(p_values) if value is not None]
    adjusted: list[float | None] = [None] * len(p_values)
    ordered = sorted(indexed, key=lambda item: item[1])
    running = 0.0
    total = len(ordered)
    for rank, (index, value) in enumerate(ordered):
        candidate = min(1.0, (total - rank) * float(value))
        running = max(running, candidate)
        adjusted[index] = running
    return adjusted


def _rankdata(values: Sequence[float]) -> list[float]:
    """Average ranks for ascending values, with deterministic tie handling."""
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    position = 0
    while position < len(order):
        end = position + 1
        while end < len(order) and math.isclose(
            values[order[end]], values[order[position]], rel_tol=1e-12, abs_tol=1e-12
        ):
            end += 1
        average_rank = ((position + 1) + end) / 2.0
        for cursor in range(position, end):
            ranks[order[cursor]] = average_rank
        position = end
    return ranks


def _paired_rank_p(differences: Sequence[float]) -> float | None:
    try:
        from scipy.stats import wilcoxon
    except ImportError as error:  # pragma: no cover
        raise RuntimeError("Install analysis dependencies: pip install -e '.[analysis]'") from error
    if len(differences) < 2:
        return None
    if all(abs(value) <= 1e-12 for value in differences):
        return 1.0
    try:
        return float(
            wilcoxon(differences, alternative="two-sided", zero_method="wilcox", method="auto").pvalue
        )
    except ValueError:
        return None


def _overall_cluster_tests(
    per_instance: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Compare algorithms after averaging profile ranks within graph skeletons."""
    try:
        from scipy.stats import friedmanchisquare
    except ImportError as error:  # pragma: no cover
        raise RuntimeError("Install analysis dependencies: pip install -e '.[analysis]'") from error

    tests: list[dict[str, Any]] = []
    pairwise: list[dict[str, Any]] = []
    grouped: dict[tuple[int, float], list[Mapping[str, Any]]] = {}
    for row in per_instance:
        grouped.setdefault((int(row["n_tasks"]), float(row["budget"])), []).append(row)

    raw_pairwise: list[dict[str, Any]] = []
    for (task_size, budget), rows in sorted(grouped.items()):
        algorithms = sorted({str(row["algorithm"]) for row in rows})
        by_instance: dict[str, dict[str, float]] = {}
        for row in rows:
            if row.get("objective_median") is None:
                continue
            by_instance.setdefault(str(row["instance_id"]), {})[str(row["algorithm"])] = float(
                row["objective_median"]
            )
        complete = {
            instance_id: values for instance_id, values in by_instance.items()
            if all(algorithm in values for algorithm in algorithms)
        }
        instance_ranks: dict[str, dict[str, float]] = {}
        for instance_id, values in complete.items():
            ranks = _rankdata([values[algorithm] for algorithm in algorithms])
            instance_ranks[instance_id] = dict(zip(algorithms, ranks))

        cluster_instance_ranks: dict[str, list[dict[str, float]]] = {}
        instance_meta = {str(row["instance_id"]): row for row in rows}
        for instance_id, ranks in instance_ranks.items():
            cluster_instance_ranks.setdefault(_cluster_id(instance_meta[instance_id]), []).append(ranks)
        cluster_ids = sorted(cluster_instance_ranks)
        cluster_rank_matrix: dict[str, list[float]] = {algorithm: [] for algorithm in algorithms}
        for cluster_id in cluster_ids:
            rank_rows = cluster_instance_ranks[cluster_id]
            for algorithm in algorithms:
                cluster_rank_matrix[algorithm].append(
                    mean(row[algorithm] for row in rank_rows)
                )

        if len(cluster_ids) >= 2 and len(algorithms) >= 3:
            statistic = friedmanchisquare(
                *[cluster_rank_matrix[algorithm] for algorithm in algorithms]
            )
            friedman_statistic = float(statistic.statistic)
            p_value = float(statistic.pvalue)
            tests.append({
                "n_tasks": task_size,
                "budget_seconds": budget,
                "budget_mode": str(rows[0].get("budget_mode", "cpu_time")),
                "budget_cpu_seconds": budget if rows[0].get("budget_mode", "cpu_time") == "cpu_time" else None,
                "budget_wall_seconds": budget if rows[0].get("budget_mode") == "wall_time" else None,
                "n_complete_instances": len(complete),
                "n_independent_graph_skeletons": len(cluster_ids),
                "n_algorithms": len(algorithms),
                "friedman_statistic": friedman_statistic,
                "p_value": p_value,
                "kendall_w": friedman_statistic / (len(cluster_ids) * (len(algorithms) - 1)),
                **{
                    f"mean_cluster_rank__{algorithm}": mean(cluster_rank_matrix[algorithm])
                    for algorithm in algorithms
                },
            })
        for first_index, algorithm_a in enumerate(algorithms):
            for algorithm_b in algorithms[first_index + 1:]:
                differences = [
                    cluster_rank_matrix[algorithm_a][index]
                    - cluster_rank_matrix[algorithm_b][index]
                    for index in range(len(cluster_ids))
                ]
                raw_pairwise.append({
                    "n_tasks": task_size,
                    "budget_seconds": budget,
                    "budget_mode": str(rows[0].get("budget_mode", "cpu_time")),
                    "budget_cpu_seconds": budget if rows[0].get("budget_mode", "cpu_time") == "cpu_time" else None,
                    "budget_wall_seconds": budget if rows[0].get("budget_mode") == "wall_time" else None,
                    "algorithm_a": algorithm_a,
                    "algorithm_b": algorithm_b,
                    "n_independent_graph_skeletons": len(cluster_ids),
                    "median_cluster_rank_difference_a_minus_b": median(differences) if differences else None,
                    "a_better_clusters": sum(value < -1e-12 for value in differences),
                    "ties": sum(abs(value) <= 1e-12 for value in differences),
                    "b_better_clusters": sum(value > 1e-12 for value in differences),
                    "p_value": _paired_rank_p(differences),
                })
    adjusted = _holm_adjust([row["p_value"] for row in raw_pairwise])
    for row, p_adjusted in zip(raw_pairwise, adjusted):
        row["p_value_holm_global"] = p_adjusted
        pairwise.append(row)
    return tests, pairwise


def analyze_time_experiment(
    run_results_path: str | Path,
    output_dir: str | Path,
    *,
    exclude_instance_ids_file: str | Path | None = None,
) -> dict[str, Any]:
    """Analyze CPU-time- or wall-time-limited archives with cluster-aware tests.

    Objective-quality repeats are collapsed to instance/algorithm/budget medians.
    Paired communication/area variants are then averaged within graph skeletons,
    so they are not treated as independent graphs. The primary time metric is
    selected from the archive's declared budget mode.
    """
    source = Path(run_results_path)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    records = _read_records(source)
    input_record_count = len(records)
    source_metadata: dict[str, Any] = {}
    standard_metadata_path = source.parent / "experiment_metadata.json"
    merge_metadata_path = source.parent / "merge_metadata.json"
    if standard_metadata_path.is_file():
        source_metadata = json.loads(standard_metadata_path.read_text(encoding="utf-8"))
    elif merge_metadata_path.is_file():
        source_metadata = json.loads(merge_metadata_path.read_text(encoding="utf-8"))
    source_config = source_metadata.get("config", source_metadata.get("compatibility_config", {}))
    preexcluded_ids = set(source_config.get("excluded_instance_ids") or [])
    budget_mode = str(records[0]["budget_mode"])
    primary_clock = records[0].get("primary_time_clock") or (
        "time.process_time (legacy float API)"
        if budget_mode == "cpu_time" and int(records[0].get("record_schema_version", 2)) < 3
        else "process_time_ns" if budget_mode == "cpu_time" else "perf_counter_ns"
    )
    excluded_ids: set[str] = set()
    if exclude_instance_ids_file is not None:
        exclusion_path = Path(exclude_instance_ids_file)
        if not exclusion_path.is_file():
            raise FileNotFoundError(f"exclusion file not found: {exclusion_path}")
        excluded_ids = {
            line.strip() for line in exclusion_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        present_ids = {str(row.get("instance_id")) for row in records}
        missing_ids = excluded_ids - present_ids
        unexplained_missing = missing_ids - preexcluded_ids
        if unexplained_missing:
            raise ValueError(
                "exclusion IDs are absent from the archive but not declared as pre-run exclusions: "
                + ", ".join(sorted(unexplained_missing)[:10])
            )
        records = [row for row in records if str(row.get("instance_id")) not in excluded_ids]
        if not records:
            raise ValueError("all CPU-time records were removed by the exclusion file")
    successful = [row for row in records if row.get("status") == "success"]
    if not successful:
        raise ValueError("the archive contains no successful CPU-time runs")

    all_by_instance: dict[tuple[int, float, str, str], list[Mapping[str, Any]]] = {}
    for row in records:
        key = (
            int(row["n_tasks"]), float(row["budget"]),
            str(row["instance_id"]), str(row["algorithm"]),
        )
        all_by_instance.setdefault(key, []).append(row)

    per_instance: list[dict[str, Any]] = []
    for (task_size, budget, instance_id, algorithm), group in sorted(all_by_instance.items()):
        successes = [row for row in group if row.get("status") == "success"]
        objectives = [float(row["objective"]) for row in successes]
        cpu_times = [float(row["cpu_time_seconds"]) for row in successes if _safe_float(row.get("cpu_time_seconds")) is not None]
        wall_times = [float(row["runtime_seconds"]) for row in successes if _safe_float(row.get("runtime_seconds")) is not None]
        cpu_utilizations = [float(row["cpu_time_utilization"]) for row in successes if _safe_float(row.get("cpu_time_utilization")) is not None]
        eval_counts = [float(row["evaluations_used"]) for row in successes if _safe_float(row.get("evaluations_used")) is not None]
        primary_times = [
            float(row.get("primary_time_seconds", row.get("cpu_time_seconds") if budget_mode == "cpu_time" else row.get("runtime_seconds")))
            for row in successes
            if _safe_float(row.get("primary_time_seconds", row.get("cpu_time_seconds") if budget_mode == "cpu_time" else row.get("runtime_seconds"))) is not None
        ]
        primary_utilizations = [
            float(row["primary_time_utilization"])
            for row in successes if _safe_float(row.get("primary_time_utilization")) is not None
        ]
        primary_overshoots = [
            float(row["primary_time_overshoot_seconds"])
            for row in successes if _safe_float(row.get("primary_time_overshoot_seconds")) is not None
        ]
        primary_throughputs = [
            float(row["evaluations_used"]) / float(row.get("primary_time_seconds"))
            for row in successes
            if _safe_float(row.get("evaluations_used")) is not None
            and _safe_float(row.get("primary_time_seconds")) is not None
            and float(row["primary_time_seconds"]) > 0
        ]
        throughputs = [
            float(row["evaluations_used"]) / float(row["cpu_time_seconds"])
            for row in successes
            if _safe_float(row.get("evaluations_used")) is not None
            and _safe_float(row.get("cpu_time_seconds")) is not None
            and float(row["cpu_time_seconds"]) > 0
        ]
        first = group[0]
        per_instance.append({
            "n_tasks": task_size,
            "budget_mode": budget_mode,
            "budget_seconds": budget,
            "budget_cpu_seconds": budget if budget_mode == "cpu_time" else None,
            "budget_wall_seconds": budget if budget_mode == "wall_time" else None,
            "budget": budget,
            "primary_time_clock": primary_clock,
            "instance_id": instance_id,
            "graph_family": first.get("graph_family"),
            "replicate": first.get("replicate"),
            "cluster_id": _cluster_id(first),
            "algorithm": algorithm,
            "n_runs": len(group),
            "n_successful": len(successes),
            "n_failed_runs_in_group": len(group) - len(successes),
            "run_success_rate": len(successes) / len(group),
            "objective_median": median(objectives) if objectives else None,
            "objective_mean": mean(objectives) if objectives else None,
            "objective_std": stdev(objectives) if len(objectives) >= 2 else None,
            "primary_time_median_seconds": median(primary_times) if primary_times else None,
            "primary_time_std_seconds": stdev(primary_times) if len(primary_times) >= 2 else None,
            "primary_time_min_seconds": min(primary_times) if primary_times else None,
            "primary_time_max_seconds": max(primary_times) if primary_times else None,
            "primary_time_utilization_median": median(primary_utilizations) if primary_utilizations else None,
            "primary_time_overshoot_median_seconds": median(primary_overshoots) if primary_overshoots else None,
            "evaluations_per_primary_second_median": median(primary_throughputs) if primary_throughputs else None,
            "cpu_time_median_seconds": median(cpu_times) if cpu_times else None,
            "cpu_time_std_seconds": stdev(cpu_times) if len(cpu_times) >= 2 else None,
            "cpu_time_min_seconds": min(cpu_times) if cpu_times else None,
            "cpu_time_max_seconds": max(cpu_times) if cpu_times else None,
            "cpu_time_utilization_median": median(cpu_utilizations) if cpu_utilizations else None,
            "wall_time_median_seconds": median(wall_times) if wall_times else None,
            "wall_time_std_seconds": stdev(wall_times) if len(wall_times) >= 2 else None,
            "evaluations_median": median(eval_counts) if eval_counts else None,
            "evaluations_std": stdev(eval_counts) if len(eval_counts) >= 2 else None,
            "evaluations_per_cpu_second_median": median(throughputs) if throughputs else None,
            "exact_reference_available": first.get("reference_objective") is not None,
        })

    # Algorithm-level summaries use instance medians as the units, not raw runs.
    grouped_summary: dict[tuple[int, float, str], list[Mapping[str, Any]]] = {}
    for row in per_instance:
        grouped_summary.setdefault((int(row["n_tasks"]), float(row["budget"]), str(row["algorithm"])), []).append(row)
    summary_rows: list[dict[str, Any]] = []
    for (task_size, budget, algorithm), rows in sorted(grouped_summary.items()):
        objectives = [
            float(row["objective_median"])
            for row in rows
            if row.get("objective_median") is not None
        ]
        times = [float(row["primary_time_median_seconds"]) for row in rows if row.get("primary_time_median_seconds") is not None]
        wall_times = [float(row["wall_time_median_seconds"]) for row in rows if row.get("wall_time_median_seconds") is not None]
        eval_rates = [float(row["evaluations_per_cpu_second_median"]) for row in rows if row.get("evaluations_per_cpu_second_median") is not None]
        within_cpu_stds = [float(row["cpu_time_std_seconds"]) for row in rows if row.get("cpu_time_std_seconds") is not None]
        within_wall_stds = [float(row["wall_time_std_seconds"]) for row in rows if row.get("wall_time_std_seconds") is not None]
        cpu_utilizations = [float(row["cpu_time_utilization_median"]) for row in rows if row.get("cpu_time_utilization_median") is not None]
        primary_utilizations = [float(row["primary_time_utilization_median"]) for row in rows if row.get("primary_time_utilization_median") is not None]
        primary_overshoots = [float(row["primary_time_overshoot_median_seconds"]) for row in rows if row.get("primary_time_overshoot_median_seconds") is not None]
        primary_throughputs = [float(row["evaluations_per_primary_second_median"]) for row in rows if row.get("evaluations_per_primary_second_median") is not None]
        evaluations = [float(row["evaluations_median"]) for row in rows if row.get("evaluations_median") is not None]
        summary_rows.append({
            "n_tasks": task_size,
            "budget_mode": budget_mode,
            "budget_seconds": budget,
            "budget_cpu_seconds": budget if budget_mode == "cpu_time" else None,
            "budget_wall_seconds": budget if budget_mode == "wall_time" else None,
            "primary_time_clock": primary_clock,
            "algorithm": algorithm,
            "n_instances": len(rows),
            "n_instances_with_success": len(objectives),
            "n_instances_without_success": len(rows) - len(objectives),
            "mean_run_success_rate": mean(float(row["run_success_rate"]) for row in rows),
            "objective_mean_across_instance_medians": mean(objectives) if objectives else None,
            "objective_median_across_instance_medians": median(objectives) if objectives else None,
            "objective_std_across_instance_medians": stdev(objectives) if len(objectives) >= 2 else None,
            "primary_time_median_seconds": median(times) if times else None,
            "primary_time_std_across_instance_medians_seconds": stdev(times) if len(times) >= 2 else None,
            "primary_time_utilization_median": median(primary_utilizations) if primary_utilizations else None,
            "primary_time_overshoot_median_seconds": median(primary_overshoots) if primary_overshoots else None,
            "evaluations_per_primary_second_median": median(primary_throughputs) if primary_throughputs else None,
            "cpu_time_median_seconds": median([float(row["cpu_time_median_seconds"]) for row in rows if row.get("cpu_time_median_seconds") is not None]) if any(row.get("cpu_time_median_seconds") is not None for row in rows) else None,
            "cpu_time_std_across_instance_medians_seconds": stdev([float(row["cpu_time_median_seconds"]) for row in rows if row.get("cpu_time_median_seconds") is not None]) if sum(row.get("cpu_time_median_seconds") is not None for row in rows) >= 2 else None,
            "cpu_time_within_instance_std_median_seconds": median(within_cpu_stds) if within_cpu_stds else None,
            "cpu_time_utilization_median": median(cpu_utilizations) if cpu_utilizations else None,
            "wall_time_median_seconds": median(wall_times) if wall_times else None,
            "wall_time_within_instance_std_median_seconds": median(within_wall_stds) if within_wall_stds else None,
            "evaluations_median": median(evaluations) if evaluations else None,
            "evaluations_per_cpu_second_median": median(eval_rates) if eval_rates else None,
            "n_independent_graph_skeletons": len({row["cluster_id"] for row in rows}),
        })

    # Time-to-target is only defined for instances with a proven reference.
    target_suffix = "cpu_seconds" if budget_mode == "cpu_time" else "wall_seconds"
    secondary_target_suffix = "wall_seconds" if budget_mode == "cpu_time" else "cpu_seconds"
    target_field_map = {
        "1_percent_gap": f"time_to_1pct_{target_suffix}",
        "0.5_percent_gap": f"time_to_0_5pct_{target_suffix}",
        "0.1_percent_gap": f"time_to_0_1pct_{target_suffix}",
        "proven_optimum": f"time_to_optimum_{target_suffix}",
    }
    secondary_target_field_map = {
        "1_percent_gap": f"time_to_1pct_{secondary_target_suffix}",
        "0.5_percent_gap": f"time_to_0_5pct_{secondary_target_suffix}",
        "0.1_percent_gap": f"time_to_0_1pct_{secondary_target_suffix}",
        "proven_optimum": f"time_to_optimum_{secondary_target_suffix}",
    }
    target_rows: list[dict[str, Any]] = []
    raw_groups: dict[tuple[int, float, str, str], list[Mapping[str, Any]]] = {}
    for row in records:
        if row.get("reference_objective") is None:
            continue
        key = (int(row["n_tasks"]), float(row["budget"]), str(row["instance_id"]), str(row["algorithm"]))
        raw_groups.setdefault(key, []).append(row)
    per_instance_targets: list[dict[str, Any]] = []
    for (task_size, budget, instance_id, algorithm), group in sorted(raw_groups.items()):
        successful_group = [row for row in group if row.get("status") == "success"]
        for target_name, field in target_field_map.items():
            hits = [float(row[field]) for row in successful_group if _safe_float(row.get(field)) is not None]
            per_instance_targets.append({
                "n_tasks": task_size,
                "budget_mode": budget_mode,
                "budget_seconds": budget,
                "budget_cpu_seconds": budget if budget_mode == "cpu_time" else None,
                "budget_wall_seconds": budget if budget_mode == "wall_time" else None,
                "instance_id": instance_id,
                "cluster_id": _cluster_id(group[0]),
                "algorithm": algorithm,
                "target": target_name,
                "n_runs": len(group),
                "n_hits": len(hits),
                "run_hit_rate": len(hits) / len(group),
                "median_primary_time_to_target_seconds": median(hits) if hits else None,
                "median_secondary_time_to_target_seconds": median([
                    float(row[secondary_target_field_map[target_name]])
                    for row in successful_group
                    if _safe_float(row.get(secondary_target_field_map[target_name])) is not None
                ]) if any(
                    _safe_float(row.get(secondary_target_field_map[target_name])) is not None
                    for row in successful_group
                ) else None,
                "primary_time_clock": primary_clock,
            })
    target_summary_groups: dict[tuple[int, float, str, str], list[Mapping[str, Any]]] = {}
    for row in per_instance_targets:
        key = (int(row["n_tasks"]), float(row["budget_seconds"]), str(row["algorithm"]), str(row["target"]))
        target_summary_groups.setdefault(key, []).append(row)
    for (task_size, budget, algorithm, target), rows in sorted(target_summary_groups.items()):
        target_times = [float(row["median_primary_time_to_target_seconds"]) for row in rows if row.get("median_primary_time_to_target_seconds") is not None]
        target_rows.append({
            "n_tasks": task_size,
            "budget_mode": budget_mode,
            "budget_seconds": budget,
            "budget_cpu_seconds": budget if budget_mode == "cpu_time" else None,
            "budget_wall_seconds": budget if budget_mode == "wall_time" else None,
            "primary_time_clock": primary_clock,
            "algorithm": algorithm,
            "target": target,
            "n_exact_reference_instances": len(rows),
            "instance_target_hit_rate_mean": mean(float(row["run_hit_rate"]) for row in rows),
            "n_instances_with_any_hit": sum(int(row["n_hits"]) > 0 for row in rows),
            "median_primary_time_to_target_across_instances_seconds": median(target_times) if target_times else None,
        })

    friedman_rows, pairwise_rows = _overall_cluster_tests(per_instance)
    _write_csv(destination / "per_instance_summary.csv", per_instance)
    _write_csv(destination / "summary_by_time_budget.csv", summary_rows)
    _write_csv(destination / "time_to_target_summary.csv", target_rows)
    _write_csv(destination / "cluster_aware_friedman_tests.csv", friedman_rows)
    _write_csv(destination / "cluster_aware_pairwise_tests.csv", pairwise_rows)

    report_lines = [
        f"# {budget_mode.replace('_', ' ').title()}-Budget Analysis",
        "",
        f"Input archive: `{source.name}`",
        f"Input records: {input_record_count:,}; retained after exclusions: {len(records):,}; "
        f"successful: {len(successful):,}; failed: {len(records) - len(successful):,}.",
        f"Excluded instance IDs: {len(excluded_ids | preexcluded_ids):,} "
        f"({len(preexcluded_ids):,} excluded before execution).",
        "",
        "## Method",
        "",
        (
            "The primary budget is process CPU time (`time.process_time_ns`) in seconds. "
            "This clock excludes time spent sleeping and measures CPU consumed by the current process."
            if budget_mode == "cpu_time" else
            "The primary budget is elapsed wall time (`time.perf_counter_ns`) in seconds. "
            "This high-resolution monotonic performance clock includes waiting and OS scheduling delays."
        ),
        "Runs are executed serially. Time measurements remain machine- and runtime-dependent.",
        "",
        "For objective-quality comparisons, repeated runs are collapsed to the median objective for each instance, algorithm and time budget. The nine communication/area variants associated with each graph skeleton are not treated as independent: ranks are averaged within `graph_family × task_size × replicate` before Friedman and paired Wilcoxon tests. Holm correction is applied globally across the pairwise tests in this archive.",
        "",
        "Deterministic heuristics are repeated to estimate timing variability. Their identical output assignments are not independent solution-quality replications; the analysis first aggregates within each instance.",
        "",
        "## Interpretation cautions",
        "",
        "Time limits are cooperative and checked before each objective evaluation. A long non-evaluation operation or an evaluation already in progress can cause overshoot; inspect the primary-time overshoot fields and `stop_reason`. The evaluation safety cap is a secondary guard.",
        "",
        "Compare time-limited results only when runs use comparable hardware, Python versions, dependency versions, thread settings and machine load. Report the recorded environment metadata. Time-to-target is available only for instances with proven exact references (currently the 12-task subset).",
        "",
        "## Outputs",
        "",
        "- `summary_by_time_budget.csv`: objective quality, primary and secondary time, evaluation throughput and within-instance timing variability.",
        "- `per_instance_summary.csv`: the instance-level observations used for cluster-aware statistics, including run variability and failure rates.",
        "- `cluster_aware_friedman_tests.csv`: overall tests based on independent graph skeletons.",
        "- `cluster_aware_pairwise_tests.csv`: paired rank comparisons with global Holm correction.",
        "- `time_to_target_summary.csv`: exact-reference target hit rates and primary/secondary-clock times.",
    ]
    (destination / "README.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    return {
        "n_records": len(records),
        "n_successful": len(successful),
        "n_failed": len(records) - len(successful),
        "n_preexcluded_instances": len(preexcluded_ids),
        "n_summary_rows": len(summary_rows),
        "n_cluster_test_rows": len(friedman_rows),
        "n_pairwise_test_rows": len(pairwise_rows),
        "output_dir": str(destination.resolve()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze CPU-time- or wall-time-limited HW/SW partitioning experiment results"
    )
    parser.add_argument("run_results", help="Path to a CPU-time or wall-time run_results.jsonl")
    parser.add_argument("--output-dir", default="time_analysis")
    parser.add_argument(
        "--exclude-instance-ids-file", default=None,
        help="Newline-delimited IDs to exclude from confirmatory inference",
    )
    args = parser.parse_args()
    result = analyze_time_experiment(
        args.run_results, args.output_dir,
        exclude_instance_ids_file=args.exclude_instance_ids_file,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
