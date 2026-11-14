"""Cluster-aware statistical analysis for Track B M9 result archives."""

from __future__ import annotations

from collections import defaultdict
import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import chi2, rankdata, wilcoxon


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON on line {line_number} of {path}") from exc
            records.append(item)
    return records


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _holm_adjust(p_values: list[float]) -> list[float]:
    if not p_values:
        return []
    order = sorted(range(len(p_values)), key=lambda idx: p_values[idx])
    adjusted = [1.0] * len(p_values)
    running = 0.0
    m = len(p_values)
    for rank, idx in enumerate(order):
        value = min(1.0, (m - rank) * p_values[idx])
        running = max(running, value)
        adjusted[idx] = running
    return adjusted


def _bootstrap_ci(values: list[float], *, seed: int = 20261113, draws: int = 5000) -> tuple[float, float]:
    array = np.asarray(values, dtype=float)
    if len(array) < 2:
        value = float(array[0]) if len(array) else math.nan
        return value, value
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(array), size=(draws, len(array)))
    means = array[indices].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return float(low), float(high)



def _cluster_friedman(values_by_algorithm: list[np.ndarray]) -> tuple[float, float, float]:
    """Friedman test with explicit tie correction and all-tie handling."""
    matrix = np.column_stack(values_by_algorithm)
    n_blocks, n_algorithms = matrix.shape
    if n_algorithms < 2 or n_blocks < 2:
        return 0.0, 1.0, 0.0
    ranked = np.vstack([rankdata(row, method="average") for row in matrix])
    rank_sums = ranked.sum(axis=0)
    statistic_uncorrected = (
        12.0 / (n_blocks * n_algorithms * (n_algorithms + 1))
        * float(np.sum(rank_sums**2))
        - 3.0 * n_blocks * (n_algorithms + 1)
    )
    tie_total = 0.0
    for row in matrix:
        _, counts = np.unique(row, return_counts=True)
        tie_total += float(np.sum(counts**3 - counts))
    tie_correction = 1.0 - tie_total / (n_blocks * (n_algorithms**3 - n_algorithms))
    if tie_correction <= 1e-15:
        return 0.0, 1.0, 0.0
    statistic = max(0.0, statistic_uncorrected / tie_correction)
    p_value = float(chi2.sf(statistic, df=n_algorithms - 1))
    kendall_w = statistic / (n_blocks * (n_algorithms - 1))
    return statistic, p_value, kendall_w

def _safe_wilcoxon(left: np.ndarray, right: np.ndarray) -> tuple[float, float]:
    difference = left - right
    if np.all(np.isclose(difference, 0.0, atol=1e-12)):
        return 0.0, 1.0
    try:
        result = wilcoxon(left, right, zero_method="wilcox", alternative="two-sided", method="auto")
        return float(result.statistic), float(result.pvalue)
    except ValueError:
        return 0.0, 1.0


def analyze_track_b_results(
    result_dir: str | Path,
    output_dir: str | Path,
    *,
    bootstrap_draws: int = 5000,
) -> dict[str, Any]:
    """Validate raw Track B records and run cluster-aware paired comparisons."""
    source = Path(result_dir)
    metadata_path = source / "experiment_metadata.json"
    records_path = source / "run_results.jsonl"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    records = _read_jsonl(records_path)
    if metadata.get("track") != "B" or metadata.get("protocol") != "m9-track-b-evaluation-budget-v1":
        raise ValueError("input is not an M9 Track B experiment archive")
    if metadata.get("status") != "completed":
        raise ValueError("Track B experiment is incomplete; only completed archives can be analyzed")

    algorithms = list(metadata["algorithms"])
    budgets = list(metadata["budgets_evaluations"])
    instance_ids = set(metadata["selected_instances"])
    expected_manifest = metadata["manifest_sha256"]
    seen: set[tuple[Any, ...]] = set()
    by_key: dict[tuple[str, str, int | None], list[dict[str, Any]]] = defaultdict(list)
    record_validation = {
        "n_records": len(records),
        "n_feasible": 0,
        "n_infeasible": 0,
        "n_duplicate_keys": 0,
        "n_manifest_mismatches": 0,
        "n_exact_reference_records": 0,
        "n_missing_schedule": 0,
    }
    paired_seeds: dict[tuple[str, int], set[int]] = defaultdict(set)
    profile_groups: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for row in records:
        if row.get("algorithm") not in algorithms:
            raise ValueError(f"unexpected algorithm in results: {row.get('algorithm')}")
        if row.get("algorithm") in ("list_scheduling", "heft") and row.get("budget_evaluations") is not None:
            raise ValueError("constructive baseline unexpectedly has an evaluation budget")
        if row.get("algorithm") in ("genetic_algorithm", "tabu_search") and row.get("budget_evaluations") not in budgets:
            raise ValueError("metaheuristic result has an unexpected evaluation budget")
        if row.get("algorithm") in ("genetic_algorithm", "tabu_search") and row.get("seed") is not None:
            paired_seeds[(row["instance_id"], int(row["run_index"]))].add(int(row["seed"]))
        profile_groups[row["skeleton_id"]].add((row["communication_profile"], row["area_profile"]))
        if row.get("manifest_sha256") != expected_manifest:
            record_validation["n_manifest_mismatches"] += 1
        if row.get("instance_id") not in instance_ids:
            raise ValueError(f"unexpected instance in results: {row.get('instance_id')}")
        if row.get("feasible"):
            record_validation["n_feasible"] += 1
        else:
            record_validation["n_infeasible"] += 1
        if row.get("schedule") is None:
            record_validation["n_missing_schedule"] += 1
        if row.get("exact_makespan") is not None:
            record_validation["n_exact_reference_records"] += 1
        key = (row["instance_id"], row["algorithm"], row.get("budget_evaluations"), row["run_index"])
        if key in seen:
            record_validation["n_duplicate_keys"] += 1
        seen.add(key)
        by_key[(row["instance_id"], row["algorithm"], row.get("budget_evaluations"))].append(row)

    if record_validation["n_manifest_mismatches"]:
        raise ValueError("one or more result rows have a different manifest hash")
    if record_validation["n_infeasible"] or record_validation["n_duplicate_keys"]:
        raise ValueError("infeasible or duplicate Track B records found; inspect raw archive")
    if record_validation["n_missing_schedule"]:
        raise ValueError("one or more result records are missing the evaluated schedule")
    if any(len(seeds) != 1 for seeds in paired_seeds.values()):
        raise ValueError("GA/Tabu seed pairing differs for an instance/run index")
    if any(len(conditions) != 4 for conditions in profile_groups.values()):
        raise ValueError("each selected graph skeleton must contain all four paired communication/area conditions")

    # Validate repetition counts and expected deterministic/matheuristic structure.
    expected_counts: dict[str, int] = {}
    instance_count = len(instance_ids)
    runs = int(metadata["stochastic_runs_per_instance_budget"])
    for algorithm in algorithms:
        if algorithm in ("list_scheduling", "heft"):
            expected = instance_count
            actual = sum(1 for row in records if row["algorithm"] == algorithm)
        else:
            expected = instance_count * len(budgets) * runs
            actual = sum(1 for row in records if row["algorithm"] == algorithm)
        expected_counts[algorithm] = expected
        if actual != expected:
            raise ValueError(f"{algorithm}: expected {expected} records but found {actual}")

    # Per-instance summaries: one-pass baselines are deliberately reused at
    # every search budget but remain one raw record per instance.
    per_instance_rows: list[dict[str, Any]] = []
    per_instance_lookup: dict[tuple[int, int, str, str], dict[str, Any]] = {}
    task_size_by_instance: dict[str, int] = {}
    skeleton_by_instance: dict[str, str] = {}
    for row in records:
        task_size_by_instance[row["instance_id"]] = int(row["n_tasks"])
        skeleton_by_instance[row["instance_id"]] = row["skeleton_id"]

    for instance_id in sorted(instance_ids):
        one_pass = {
            algorithm: by_key[(instance_id, algorithm, None)]
            for algorithm in algorithms if algorithm in ("list_scheduling", "heft")
        }
        for budget in budgets:
            for algorithm in algorithms:
                if algorithm in ("list_scheduling", "heft"):
                    group = one_pass[algorithm]
                else:
                    group = by_key[(instance_id, algorithm, budget)]
                if not group:
                    raise ValueError(f"missing result group: {instance_id}, {algorithm}, {budget}")
                makespans = [float(item["makespan"]) for item in group]
                best = min(makespans)
                exact_values = [float(item["exact_makespan"]) for item in group if item.get("exact_makespan") is not None]
                exact = exact_values[0] if exact_values else None
                summary = {
                    "instance_id": instance_id,
                    "skeleton_id": skeleton_by_instance[instance_id],
                    "n_tasks": task_size_by_instance[instance_id],
                    "graph_family": group[0]["graph_family"],
                    "communication_profile": group[0]["communication_profile"],
                    "area_profile": group[0]["area_profile"],
                    "algorithm": algorithm,
                    "budget_evaluations": budget,
                    "n_runs": len(group),
                    "makespan_median": float(np.median(makespans)),
                    "makespan_mean": float(np.mean(makespans)),
                    "makespan_std": float(np.std(makespans, ddof=1)) if len(makespans) > 1 else 0.0,
                    "runtime_median_seconds": float(np.median([item["runtime_seconds"] for item in group])),
                    "evaluations_median": float(np.median([item["evaluations"] for item in group])),
                    "exact_makespan": exact,
                    "optimality_gap_pct": (
                        (float(np.median(makespans)) - exact) / exact * 100.0 if exact is not None else None
                    ),
                    "is_constructive_baseline": algorithm in ("list_scheduling", "heft"),
                }
                per_instance_rows.append(summary)
                per_instance_lookup[(summary["n_tasks"], budget, instance_id, algorithm)] = summary

    # Normalize to the best observed algorithm on each instance; aggregate the
    # four paired profile variants inside each independent graph skeleton.
    cluster_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    friedman_rows: list[dict[str, Any]] = []
    pairwise_rows: list[dict[str, Any]] = []
    sizes = sorted(set(task_size_by_instance.values()))
    unadjusted_pairwise: list[float] = []
    pairwise_index: list[int] = []

    for size in sizes:
        size_instances = sorted(iid for iid in instance_ids if task_size_by_instance[iid] == size)
        for budget in budgets:
            instance_gap: dict[tuple[str, str], float] = {}
            instance_rank: dict[tuple[str, str], float] = {}
            for iid in size_instances:
                values = {
                    algorithm: per_instance_lookup[(size, budget, iid, algorithm)]["makespan_median"]
                    for algorithm in algorithms
                }
                best_value = min(values.values())
                ranked = rankdata([values[algorithm] for algorithm in algorithms], method="average")
                for idx, algorithm in enumerate(algorithms):
                    instance_gap[(iid, algorithm)] = (values[algorithm] / best_value - 1.0) * 100.0
                    instance_rank[(iid, algorithm)] = float(ranked[idx])

            cluster_groups: dict[str, list[str]] = defaultdict(list)
            for iid in size_instances:
                cluster_groups[skeleton_by_instance[iid]].append(iid)
            cluster_values = {algorithm: [] for algorithm in algorithms}
            cluster_rank_values = {algorithm: [] for algorithm in algorithms}
            for skeleton_id, ids in sorted(cluster_groups.items()):
                for algorithm in algorithms:
                    gap_value = float(np.mean([instance_gap[(iid, algorithm)] for iid in ids]))
                    rank_value = float(np.mean([instance_rank[(iid, algorithm)] for iid in ids]))
                    cluster_values[algorithm].append(gap_value)
                    cluster_rank_values[algorithm].append(rank_value)
                    cluster_rows.append({
                        "n_tasks": size,
                        "budget_evaluations": budget,
                        "skeleton_id": skeleton_id,
                        "algorithm": algorithm,
                        "mean_relative_gap_to_best_pct": gap_value,
                        "mean_instance_rank": rank_value,
                        "n_paired_profile_instances": len(ids),
                    })

            for algorithm in algorithms:
                gaps = cluster_values[algorithm]
                ranks = cluster_rank_values[algorithm]
                ci_low, ci_high = _bootstrap_ci(gaps, seed=20261113 + size * 100 + budget + algorithms.index(algorithm), draws=bootstrap_draws)
                summary_rows.append({
                    "n_tasks": size,
                    "budget_evaluations": budget,
                    "algorithm": algorithm,
                    "mean_rank": float(np.mean(ranks)),
                    "median_rank": float(np.median(ranks)),
                    "mean_relative_gap_to_best_pct": float(np.mean(gaps)),
                    "median_relative_gap_to_best_pct": float(np.median(gaps)),
                    "cluster_bootstrap_gap_ci95_low": ci_low,
                    "cluster_bootstrap_gap_ci95_high": ci_high,
                    "n_independent_skeletons": len(gaps),
                })

            if len(cluster_groups) >= 3 and len(algorithms) >= 3:
                values = [np.asarray(cluster_values[algorithm], dtype=float) for algorithm in algorithms]
                statistic, p_value, kendall_w = _cluster_friedman(values)
                friedman_rows.append({
                    "n_tasks": size,
                    "budget_evaluations": budget,
                    "n_skeletons": len(cluster_groups),
                    "n_algorithms": len(algorithms),
                    "friedman_statistic": statistic,
                    "p_value": p_value,
                    "kendall_w": kendall_w,
                })

            for left_idx, left_alg in enumerate(algorithms):
                for right_alg in algorithms[left_idx + 1:]:
                    left = np.asarray(cluster_values[left_alg], dtype=float)
                    right = np.asarray(cluster_values[right_alg], dtype=float)
                    statistic, p_value = _safe_wilcoxon(left, right)
                    row = {
                        "n_tasks": size,
                        "budget_evaluations": budget,
                        "algorithm_a": left_alg,
                        "algorithm_b": right_alg,
                        "mean_gap_difference_a_minus_b_pct_points": float(np.mean(left - right)),
                        "median_gap_difference_a_minus_b_pct_points": float(np.median(left - right)),
                        "wilcoxon_statistic": statistic,
                        "p_value": p_value,
                        "n_independent_skeletons": len(left),
                        "holm_adjusted_p_global": None,
                    }
                    pairwise_rows.append(row)
                    unadjusted_pairwise.append(p_value)
                    pairwise_index.append(len(pairwise_rows) - 1)

    adjusted = _holm_adjust(unadjusted_pairwise)
    for idx, value in zip(pairwise_index, adjusted):
        pairwise_rows[idx]["holm_adjusted_p_global"] = value

    friedman_adjusted = _holm_adjust([row["p_value"] for row in friedman_rows])
    for row, adjusted_p in zip(friedman_rows, friedman_adjusted):
        row["holm_adjusted_p_global"] = adjusted_p

    exact_rows = [row for row in per_instance_rows if row["exact_makespan"] is not None]
    exact_summary: list[dict[str, Any]] = []
    for size in sorted({int(row["n_tasks"]) for row in exact_rows}):
        for budget in budgets:
            for algorithm in algorithms:
                subset = [row for row in exact_rows if row["n_tasks"] == size and row["budget_evaluations"] == budget and row["algorithm"] == algorithm]
                gaps = [float(row["optimality_gap_pct"]) for row in subset if row["optimality_gap_pct"] is not None]
                if subset:
                    exact_summary.append({
                        "n_tasks": size,
                        "budget_evaluations": budget,
                        "algorithm": algorithm,
                        "n_exact_instances": len(subset),
                        "mean_optimality_gap_pct": float(np.mean(gaps)),
                        "median_optimality_gap_pct": float(np.median(gaps)),
                        "instances_exact_at_median": sum(math.isclose(float(row["optimality_gap_pct"]), 0.0, abs_tol=1e-9) for row in subset),
                    })

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "per_instance_algorithm_summary.csv", per_instance_rows)
    _write_csv(output / "cluster_algorithm_summary.csv", cluster_rows)
    _write_csv(output / "algorithm_rank_and_gap_summary.csv", summary_rows)
    _write_csv(output / "cluster_aware_friedman_tests.csv", friedman_rows)
    _write_csv(output / "pairwise_cluster_tests_holm.csv", pairwise_rows)
    _write_csv(output / "exact_reference_gap_summary.csv", exact_summary)
    _write_csv(output / "record_validation.csv", [record_validation])

    plot_files: list[str] = []
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        for size in sizes:
            fig, ax = plt.subplots(figsize=(9, 5))
            for algorithm in algorithms:
                points = [row for row in summary_rows if row["n_tasks"] == size and row["algorithm"] == algorithm]
                points.sort(key=lambda row: row["budget_evaluations"])
                ax.plot(
                    [row["budget_evaluations"] for row in points],
                    [row["mean_rank"] for row in points],
                    marker="o", label=algorithm,
                )
            ax.set_xlabel("Objective-evaluation budget")
            ax.set_ylabel("Mean rank across independent graph skeletons (lower is better)")
            ax.set_title(f"Track B M9 algorithm ranks, n={size}")
            ax.set_xscale("log")
            ax.grid(True, alpha=0.25)
            ax.legend(fontsize=8)
            filename = f"mean_rank_n{size}.png"
            fig.tight_layout()
            fig.savefig(output / filename, dpi=160)
            plt.close(fig)
            plot_files.append(filename)
    except ImportError:
        pass

    summary = {
        "track": "B",
        "protocol": metadata["protocol"],
        "n_records": len(records),
        "n_instances": instance_count,
        "n_algorithms": len(algorithms),
        "algorithms": algorithms,
        "budgets": budgets,
        "n_task_sizes": sizes,
        "n_pairwise_tests": len(pairwise_rows),
        "n_friedman_tests": len(friedman_rows),
        "validation": record_validation,
        "expected_records_by_algorithm": expected_counts,
        "outputs": [
            "per_instance_algorithm_summary.csv", "cluster_algorithm_summary.csv",
            "algorithm_rank_and_gap_summary.csv", "cluster_aware_friedman_tests.csv",
            "pairwise_cluster_tests_holm.csv", "exact_reference_gap_summary.csv",
            "record_validation.csv", *plot_files,
        ],
    }
    (output / "analysis_metadata.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
    )
    (output / "README.md").write_text(_analysis_readme(summary, summary_rows, friedman_rows), encoding="utf-8")
    return summary


def _analysis_readme(
    metadata: dict[str, Any], summary_rows: list[dict[str, Any]], friedman_rows: list[dict[str, Any]]
) -> str:
    lines = [
        "# Track B M9 analysis", "",
        f"Validated **{metadata['n_records']:,}** records across **{metadata['n_instances']}** instances.",
        f"Algorithms: {', '.join(metadata['algorithms'])}.",
        f"Evaluation budgets: {', '.join(str(value) for value in metadata['budgets'])}.", "",
        "## Methodology", "",
        "The two constructive baselines (List Scheduling and HEFT-inspired) are run once per instance. "
        "Their one-pass results are reused as budget-independent reference baselines in each search-budget comparison. "
        "GA and Tabu Search are repeated with paired instance/run seeds at each evaluation budget.", "",
        "The four communication/area variants within a graph skeleton are paired conditions. "
        "They are first summarized within skeleton; the independent statistical unit is the graph skeleton, "
        "not the individual profile instance.", "",
        "Per-instance stochastic results use the median across runs. Relative gaps are measured against "
        "the best observed algorithm on that instance and budget. Exact optimality gaps are reported only "
        "for the six-task subset with exhaustive references.", "",
        "Pairwise Wilcoxon signed-rank tests use skeleton-level paired values. Holm adjustment is global "
        "across all pairwise comparisons in this analysis.", "",
        "## Overall tests", "",
        "| Tasks | Budget | Friedman p | Kendall W |", "|---:|---:|---:|---:|",
    ]
    for row in friedman_rows:
        lines.append(
            f"| {row['n_tasks']} | {row['budget_evaluations']} | {row['p_value']:.5g} | {row['kendall_w']:.3f} |"
        )
    lines.extend(["", "## Algorithm summary", "", "See `algorithm_rank_and_gap_summary.csv` for cluster-level mean ranks, "
                  "relative gaps and bootstrap confidence intervals.", "", "## Validation", "",
                  "See `record_validation.csv` and `analysis_metadata.json` for completeness and integrity counts.", "",
                  "## Interpretation cautions", "",
                  "- List Scheduling and HEFT are one-pass constructive baselines, not given the same search-evaluation budget as GA/Tabu.",
                  "- The exact references cover only six-task instances.",
                  "- Track B results must not be numerically compared with Track A additive-cost objectives.",
                  "- This synthetic benchmark is tied to the stated CPU/FPGA model; it does not model a contended DMA/bus resource.", ""])
    return "\n".join(lines)
