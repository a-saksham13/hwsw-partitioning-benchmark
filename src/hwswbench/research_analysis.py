"""Statistical and graphical analysis for Track A benchmark experiments.

Stochastic repeats are reduced to one median objective per
instance/algorithm/budget. Related communication/area variants are then
collapsed to paired graph-skeleton clusters for inferential comparisons, so
profile variants are not incorrectly treated as independent observations.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median, mean, stdev
from typing import Any, Mapping, Sequence

from .analysis import load_run_records
from .io import load_problem_json


PAIR_FIELDS = ("instance_id", "algorithm", "budget")
ALGORITHM_ORDER = (
    "random_search",
    "simulated_annealing",
    "genetic_algorithm",
    "binary_pso",
    "greedy_improvement",
    "tabu_search",
    "tabu_search_diversified",
    "fm_partitioning",
    "iterated_hill_climbing",
)
DEFAULT_TAUS = (1.0, 1.01, 1.05, 1.10, 1.25, 1.5, 2.0, 4.0, 8.0)
FRIEDMAN_PERMUTATION_SAMPLES = 50_000
FRIEDMAN_PERMUTATION_BATCH = 5_000


def _write_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _holm_adjust(p_values: Sequence[float]) -> list[float]:
    """Holm step-down adjusted p-values, returned in original order."""
    if not p_values:
        return []
    indexed = sorted(enumerate(p_values), key=lambda item: item[1])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    m = len(p_values)
    for rank, (original_index, p_value) in enumerate(indexed):
        candidate = min(1.0, (m - rank) * p_value)
        running = max(running, candidate)
        adjusted[original_index] = running
    return adjusted


def _rank_biserial(differences: Sequence[float]) -> float | None:
    """Wilcoxon matched-pairs rank-biserial effect for A-minus-B differences."""
    try:
        from scipy.stats import rankdata
    except ImportError as error:  # pragma: no cover - exercised without optional extra
        raise RuntimeError("Install analysis dependencies: pip install -e '.[analysis]'") from error
    nonzero = [float(value) for value in differences if abs(float(value)) > 1e-12]
    if not nonzero:
        return 0.0
    ranks = rankdata([abs(value) for value in nonzero], method="average")
    positive_rank_sum = sum(rank for value, rank in zip(nonzero, ranks) if value > 0)
    negative_rank_sum = sum(rank for value, rank in zip(nonzero, ranks) if value < 0)
    denominator = positive_rank_sum + negative_rank_sum
    return (positive_rank_sum - negative_rank_sum) / denominator if denominator else None


def _paired_test(differences: Sequence[float]) -> tuple[float | None, float | None]:
    """Two-sided Wilcoxon test; all-zero differences return p=1."""
    try:
        from scipy.stats import wilcoxon
    except ImportError as error:  # pragma: no cover
        raise RuntimeError("Install analysis dependencies: pip install -e '.[analysis]'") from error
    values = [float(value) for value in differences]
    nonzero = [value for value in values if abs(value) > 1e-12]
    if len(values) < 2:
        return None, _rank_biserial(values)
    if not nonzero:
        return 1.0, 0.0
    try:
        result = wilcoxon(values, alternative="two-sided", zero_method="wilcox", method="auto")
        return float(result.pvalue), _rank_biserial(values)
    except ValueError:
        return None, _rank_biserial(values)


def _aggregate_runs(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, int], list[Mapping[str, Any]]] = {}
    for record in records:
        key = (str(record["instance_id"]), str(record["algorithm"]), int(record["budget"]))
        grouped.setdefault(key, []).append(record)
    rows: list[dict[str, Any]] = []
    for (instance_id, algorithm, budget), group in sorted(grouped.items()):
        successes = [r for r in group if r.get("status") == "success"]
        objectives = [float(r["objective"]) for r in successes if _safe_float(r.get("objective")) is not None]
        gaps = [float(r["optimality_gap_percent"]) for r in successes
                if _safe_float(r.get("optimality_gap_percent")) is not None]
        runtimes = [float(r["runtime_seconds"]) for r in successes
                    if _safe_float(r.get("runtime_seconds")) is not None]
        row = {
            "instance_id": instance_id,
            "cluster_id": f"{group[0].get('graph_family')}|n{int(group[0].get('n_tasks', 0)):03d}|r{int(group[0].get('replicate', 0)):02d}",
            "replicate": group[0].get("replicate"),
            "algorithm": algorithm,
            "budget": budget,
            "graph_family": group[0].get("graph_family"),
            "n_tasks": group[0].get("n_tasks"),
            "n_edges": group[0].get("n_edges"),
            "communication_profile": group[0].get("communication_profile"),
            "area_profile": group[0].get("area_profile"),
            "n_runs": len(group),
            "n_successful": len(successes),
            "run_success_rate": len(successes) / len(group),
            "objective_median": median(objectives) if objectives else None,
            "objective_mean": mean(objectives) if objectives else None,
            "objective_std": stdev(objectives) if len(objectives) >= 2 else None,
            "objective_min": min(objectives) if objectives else None,
            "objective_max": max(objectives) if objectives else None,
            "runtime_median_seconds": median(runtimes) if runtimes else None,
            "optimality_gap_median_percent": median(gaps) if gaps else None,
            "reference_reach_rate": (
                sum(bool(r.get("reached_proven_optimum")) for r in successes
                    if r.get("reached_proven_optimum") is not None) /
                sum(r.get("reached_proven_optimum") is not None for r in successes)
                if any(r.get("reached_proven_optimum") is not None for r in successes) else None
            ),
        }
        rows.append(row)
    return rows


def _complete_matrix(
    aggregated: Sequence[Mapping[str, Any]], budget: int, algorithms: Sequence[str],
    group_filter: tuple[str, Any] | None = None,
) -> tuple[list[str], dict[str, list[float]]]:
    candidates = [r for r in aggregated if int(r["budget"]) == budget]
    if group_filter is not None:
        key, value = group_filter
        candidates = [r for r in candidates if r.get(key) == value]
    by_instance: dict[str, dict[str, float]] = {}
    for row in candidates:
        value = _safe_float(row.get("objective_median"))
        if value is None or row.get("run_success_rate") != 1.0:
            continue
        by_instance.setdefault(str(row["instance_id"]), {})[str(row["algorithm"])] = value
    selected_ids = sorted(
        instance_id for instance_id, values in by_instance.items()
        if all(algorithm in values for algorithm in algorithms)
    )
    matrix = {algorithm: [by_instance[i][algorithm] for i in selected_ids] for algorithm in algorithms}
    return selected_ids, matrix


def _friedman_permutation_p_value(
    values_by_algorithm: Mapping[str, Sequence[float]],
    algorithms: Sequence[str],
    *,
    seed: int,
    samples: int = FRIEDMAN_PERMUTATION_SAMPLES,
) -> float:
    """Monte Carlo paired-label permutation p-value for the Friedman statistic.

    Algorithm labels are permuted independently within each graph-skeleton
    block. The observed within-block rank multiset (including any ties) is
    preserved. A plus-one correction avoids a zero Monte Carlo p-value.
    """
    import numpy as np
    from scipy.stats import rankdata

    values = np.asarray(
        [[float(values_by_algorithm[a][i]) for a in algorithms]
         for i in range(len(values_by_algorithm[algorithms[0]]))],
        dtype=float,
    )
    n, k = values.shape
    if n < 2 or k < 3 or samples < 1:
        return 1.0

    ranks = np.vstack([rankdata(row, method="average") for row in values])

    def statistic_from_rank_sums(rank_sums: Any) -> Any:
        statistic = (
            12.0 / (n * k * (k + 1)) * np.sum(rank_sums * rank_sums, axis=-1)
            - 3.0 * n * (k + 1)
        )
        # Friedman tie correction. The tie pattern is invariant under
        # within-block relabelling, so the same correction applies to all draws.
        tie_term = 0
        for row in values:
            _, counts = np.unique(row, return_counts=True)
            tie_term += int(np.sum(counts[counts > 1] ** 3 - counts[counts > 1]))
        correction = 1.0 - tie_term / (n * (k**3 - k))
        if correction <= 1e-15:
            return np.zeros_like(statistic)
        return statistic / correction

    observed = float(statistic_from_rank_sums(ranks.sum(axis=0)))
    if observed <= 1e-15:
        return 1.0

    rng = np.random.default_rng(seed)
    exceedances = 0
    for start in range(0, samples, FRIEDMAN_PERMUTATION_BATCH):
        batch_n = min(FRIEDMAN_PERMUTATION_BATCH, samples - start)
        order = np.argsort(rng.random((batch_n, n, k)), axis=2)
        tiled_ranks = np.broadcast_to(ranks, (batch_n, n, k))
        permuted = np.take_along_axis(tiled_ranks, order, axis=2)
        permuted_statistic = statistic_from_rank_sums(permuted.sum(axis=1))
        exceedances += int(np.count_nonzero(permuted_statistic >= observed - 1e-12))
    return (exceedances + 1) / (samples + 1)


def _friedman_row(
    budget: int, label: str, algorithms: Sequence[str], instance_ids: Sequence[str],
    matrix: Mapping[str, Sequence[float]],
) -> dict[str, Any]:
    from scipy.stats import friedmanchisquare, rankdata

    n = len(instance_ids)
    k = len(algorithms)
    seed_material = f"hwswbench-friedman-v1|{budget}|{label}|{'|'.join(algorithms)}|{n}"
    permutation_seed = int.from_bytes(hashlib.sha256(seed_material.encode()).digest()[:8], "big")
    row: dict[str, Any] = {
        "budget": budget, "group": label, "n_instances": n, "n_algorithms": k,
        "friedman_statistic": None, "p_value": None, "permutation_p_value": None,
        "permutation_samples": FRIEDMAN_PERMUTATION_SAMPLES,
        "permutation_seed": permutation_seed, "kendall_w": None,
    }
    if n < 2 or k < 3:
        return row
    arrays = [list(matrix[algorithm]) for algorithm in algorithms]
    try:
        test = friedmanchisquare(*arrays)
        statistic = float(test.statistic)
        p_value = float(test.pvalue)
        if math.isfinite(statistic) and math.isfinite(p_value):
            row["friedman_statistic"] = statistic
            row["p_value"] = p_value
            row["kendall_w"] = statistic / (n * (k - 1)) if n * (k - 1) else None
        row["permutation_p_value"] = _friedman_permutation_p_value(
            matrix, algorithms, seed=permutation_seed,
        )
    except ValueError:
        pass
    ranks = [rankdata([matrix[a][i] for a in algorithms], method="average")
             for i in range(n)]
    for index, algorithm in enumerate(algorithms):
        row[f"mean_rank__{algorithm}"] = mean(float(r[index]) for r in ranks)
    return row


def _build_pairwise_tests(
    budget: int, label: str, algorithms: Sequence[str], instance_ids: Sequence[str],
    matrix: Mapping[str, Sequence[float]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []
    for i, algorithm_a in enumerate(algorithms):
        for algorithm_b in algorithms[i + 1:]:
            differences = [a - b for a, b in zip(matrix[algorithm_a], matrix[algorithm_b])]
            p_value, effect = _paired_test(differences)
            wins = sum(d < -1e-12 for d in differences)
            losses = sum(d > 1e-12 for d in differences)
            ties = len(differences) - wins - losses
            row = {
                "budget": budget, "group": label,
                "algorithm_a": algorithm_a, "algorithm_b": algorithm_b,
                "n_paired_instances": len(instance_ids),
                "median_relative_ratio_difference_a_minus_b": median(differences) if differences else None,
                "a_wins": wins, "ties": ties, "b_wins": losses,
                "wilcoxon_p_value": p_value,
                "rank_biserial_a_minus_b": effect,
            }
            row["wilcoxon_p_value"] = p_value
            pending.append(row)
    rows.extend(pending)
    return rows


def _instance_performance_profiles(
    budget: int, algorithms: Sequence[str], instance_ids: Sequence[str],
    matrix: Mapping[str, Sequence[float]],
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    ratios: dict[str, list[float]] = {algorithm: [] for algorithm in algorithms}
    for index, instance_id in enumerate(instance_ids):
        best = min(matrix[a][index] for a in algorithms)
        denominator = max(abs(best), 1e-12)
        for algorithm in algorithms:
            ratios[algorithm].append(matrix[algorithm][index] / denominator)
    for algorithm in algorithms:
        values = ratios[algorithm]
        for tau in DEFAULT_TAUS:
            result.append({
                "budget": budget, "algorithm": algorithm, "tau": tau,
                "proportion_solved": sum(value <= tau + 1e-12 for value in values) / len(values)
                if values else None,
                "n_instances": len(values),
            })
    return result


def _load_feature_table(suite_root: str | Path) -> dict[str, dict[str, Any]]:
    root = Path(suite_root)
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    features: dict[str, dict[str, Any]] = {}
    for entry in manifest["instances"]:
        path = root / entry["path"]
        problem, metadata = load_problem_json(path)
        graph = metadata.get("graph_metrics", {})
        cost = metadata.get("cost_metrics", {})
        factors = metadata.get("factors", {})
        resource = metadata.get("resource_metrics", {})
        features[entry["instance_id"]] = {
            "instance_id": entry["instance_id"],
            "graph_family": entry["graph_family"],
            "n_tasks": problem.n_tasks,
            "n_edges": len(problem.edges),
            "dag_density": graph.get("dag_density"),
            "average_undirected_degree": graph.get("average_undirected_degree"),
            "critical_path_nodes": graph.get("critical_path_nodes"),
            "n_sources": graph.get("n_sources"),
            "n_sinks": graph.get("n_sinks"),
            "normalized_communication_ratio": cost.get("normalized_communication_ratio"),
            "total_edge_communication_cost": cost.get("total_edge_communication_cost"),
            "positive_sw_to_hw_savings": cost.get("positive_sw_to_hw_savings"),
            "area_capacity_fraction": factors.get("area_capacity_fraction"),
            "total_hardware_area": resource.get("total_hardware_area"),
            "hardware_area_limit": problem.hw_area_limit,
        }
    return features


def _make_instance_metrics(
    aggregated: Sequence[Mapping[str, Any]], budgets: Sequence[int], algorithms: Sequence[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build complete-case instance metrics and descriptive performance profiles."""
    from scipy.stats import rankdata

    instance_rows: list[dict[str, Any]] = []
    profile_rows: list[dict[str, Any]] = []
    for budget in budgets:
        ids, matrix = _complete_matrix(aggregated, budget, algorithms)
        by_id = {str(row["instance_id"]): row for row in aggregated
                 if int(row["budget"]) == budget}
        for index, instance_id in enumerate(ids):
            values = [matrix[algorithm][index] for algorithm in algorithms]
            ranks = rankdata(values, method="average")
            best = min(values)
            for j, algorithm in enumerate(algorithms):
                metadata = by_id[instance_id]
                instance_rows.append({
                    "budget": budget,
                    "instance_id": instance_id,
                    "cluster_id": metadata["cluster_id"],
                    "graph_family": metadata["graph_family"],
                    "n_tasks": metadata["n_tasks"],
                    "communication_profile": metadata["communication_profile"],
                    "area_profile": metadata["area_profile"],
                    "algorithm": algorithm,
                    "objective_median": values[j],
                    "relative_ratio_to_best": values[j] / max(abs(best), 1e-12),
                    "instance_rank": float(ranks[j]),
                })
            denominator = max(abs(best), 1e-12)
            for algorithm in algorithms:
                ratio = matrix[algorithm][index] / denominator
                for tau in DEFAULT_TAUS:
                    profile_rows.append({
                        "budget": budget, "algorithm": algorithm, "tau": tau,
                        "instance_id": instance_id, "ratio": ratio,
                        "solved": int(ratio <= tau + 1e-12),
                    })
    return instance_rows, profile_rows


def _cluster_matrix(
    instance_metrics: Sequence[Mapping[str, Any]], budget: int, algorithms: Sequence[str],
    group_filter: tuple[str, Any] | None = None,
) -> tuple[list[str], dict[str, list[float]], dict[str, list[float]], list[dict[str, Any]]]:
    """Collapse paired profile variants into independent task-graph clusters.

    For the core suite each (family, size, replicate) skeleton appears in nine
    communication x area variants. Communication- or area-specific strata have
    three paired variants. Every cluster must be complete for its expected
    number of variants; this avoids treating those related variants as
    independent samples in significance tests.
    """
    candidates = [r for r in instance_metrics if int(r["budget"]) == budget]
    expected_variants = 9
    if group_filter is not None:
        dimension, value = group_filter
        candidates = [r for r in candidates if r.get(dimension) == value]
        if dimension in {"communication_profile", "area_profile"}:
            expected_variants = 3
    by_cluster: dict[str, dict[str, list[Mapping[str, Any]]]] = {}
    cluster_meta: dict[str, dict[str, Any]] = {}
    for row in candidates:
        cluster_id = str(row["cluster_id"])
        by_cluster.setdefault(cluster_id, {}).setdefault(str(row["algorithm"]), []).append(row)
        cluster_meta[cluster_id] = {
            "cluster_id": cluster_id,
            "graph_family": row["graph_family"],
            "n_tasks": row["n_tasks"],
            "n_subinstances": len({
                str(r["instance_id"]) for r in candidates if str(r["cluster_id"]) == cluster_id
            }),
        }
    from scipy.stats import rankdata

    selected: list[str] = []
    ratio_matrix = {a: [] for a in algorithms}
    rank_matrix = {a: [] for a in algorithms}
    for cluster_id in sorted(by_cluster):
        per_algorithm = by_cluster[cluster_id]
        if not all(a in per_algorithm for a in algorithms):
            continue
        instance_sets = [
            {str(row["instance_id"]) for row in per_algorithm[a]} for a in algorithms
        ]
        common_instances = set.intersection(*instance_sets) if instance_sets else set()
        if len(common_instances) != expected_variants:
            continue
        selected.append(cluster_id)
        cluster_ratios: list[float] = []
        for algorithm in algorithms:
            rows = [r for r in per_algorithm[algorithm] if str(r["instance_id"]) in common_instances]
            cluster_ratio = mean(float(r["relative_ratio_to_best"]) for r in rows)
            ratio_matrix[algorithm].append(cluster_ratio)
            cluster_ratios.append(cluster_ratio)
        cluster_ranks = rankdata(cluster_ratios, method="average")
        for index, algorithm in enumerate(algorithms):
            rank_matrix[algorithm].append(float(cluster_ranks[index]))
    meta_rows = [cluster_meta[cluster_id] for cluster_id in selected]
    return selected, ratio_matrix, rank_matrix, meta_rows


def _aggregate_profiles(profile_instance_rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str, float], list[int]] = {}
    for row in profile_instance_rows:
        key = (int(row["budget"]), str(row["algorithm"]), float(row["tau"]))
        grouped.setdefault(key, []).append(int(row["solved"]))
    return [
        {"budget": key[0], "algorithm": key[1], "tau": key[2],
         "proportion_solved": mean(values), "n_instances": len(values)}
        for key, values in sorted(grouped.items())
    ]


def _build_feature_correlations(
    instance_metrics: Sequence[Mapping[str, Any]], features: Mapping[str, Mapping[str, Any]],
    budgets: Sequence[int], algorithms: Sequence[str],
) -> list[dict[str, Any]]:
    """Exploratory cluster-level Spearman associations; no causal interpretation."""
    from scipy.stats import spearmanr

    output: list[dict[str, Any]] = []
    feature_names = (
        "n_tasks", "n_edges", "dag_density", "average_undirected_degree",
        "critical_path_nodes", "normalized_communication_ratio",
        "total_edge_communication_cost", "positive_sw_to_hw_savings",
        "area_capacity_fraction", "hardware_area_limit",
    )
    for budget in budgets:
        candidates = [r for r in instance_metrics if int(r["budget"]) == budget]
        for algorithm in algorithms:
            by_cluster: dict[str, list[Mapping[str, Any]]] = {}
            for row in candidates:
                if row["algorithm"] == algorithm:
                    by_cluster.setdefault(str(row["cluster_id"]), []).append(row)
            for feature_name in feature_names:
                xs: list[float] = []
                ys: list[float] = []
                for cluster_id, rows in sorted(by_cluster.items()):
                    instance_ids = {str(r["instance_id"]) for r in rows}
                    paired_features = [features[i].get(feature_name) for i in instance_ids if i in features]
                    paired_features = [float(v) for v in paired_features if _safe_float(v) is not None]
                    if not paired_features:
                        continue
                    xs.append(mean(paired_features))
                    ys.append(mean(float(r["relative_ratio_to_best"]) for r in rows))
                if len(xs) < 5:
                    continue
                if len(set(xs)) < 2 or len(set(ys)) < 2:
                    rho, p_value = None, None
                else:
                    test = spearmanr(xs, ys)
                    rho = float(test.statistic) if math.isfinite(float(test.statistic)) else None
                    p_value = float(test.pvalue) if math.isfinite(float(test.pvalue)) else None
                output.append({
                    "budget": budget, "algorithm": algorithm, "feature": feature_name,
                    "n_independent_graph_clusters": len(xs), "spearman_rho": rho,
                    "p_value_exploratory": p_value,
                    "interpretation_warning": "Exploratory cluster-level association; not causal.",
                })
    return output


def _build_convergence_summary(
    records: Sequence[Mapping[str, Any]], budgets: Sequence[int], algorithms: Sequence[str]
) -> list[dict[str, Any]]:
    """Summarize exact-reference convergence using cluster-balanced trajectories."""
    targets = tuple(i / 10 for i in range(1, 11))
    # First reduce repeated seeds to an instance-level median trajectory.
    run_gaps: dict[tuple[int, str, str, float], list[float]] = {}
    instance_cluster: dict[str, str] = {}
    for record in records:
        if record.get("status") != "success" or record.get("reference_objective") is None:
            continue
        algorithm = str(record["algorithm"])
        if algorithm not in algorithms:
            continue
        budget = int(record["budget"])
        instance_id = str(record["instance_id"])
        cluster_id = f"{record.get('graph_family')}|n{int(record.get('n_tasks', 0)):03d}|r{int(record.get('replicate', 0)):02d}"
        instance_cluster[instance_id] = cluster_id
        points = record.get("convergence") or []
        if not points:
            continue
        reference = float(record["reference_objective"])
        denominator = max(abs(reference), 1e-12)
        ordered = sorted(points, key=lambda item: int(item["evaluations"]))
        for fraction in targets:
            evaluation_target = max(1, math.ceil(fraction * budget))
            eligible = [point for point in ordered if int(point["evaluations"]) <= evaluation_target]
            point = eligible[-1] if eligible else ordered[0]
            gap = 100.0 * max(0.0, float(point["best_objective"]) - reference) / denominator
            key = (budget, algorithm, instance_id, fraction)
            run_gaps.setdefault(key, []).append(gap)

    # Reduce to per-instance medians, then equal-weight independent graph clusters.
    cluster_gaps: dict[tuple[int, str, str, float], list[float]] = {}
    for (budget, algorithm, instance_id, fraction), values in run_gaps.items():
        cluster_id = instance_cluster[instance_id]
        key = (budget, algorithm, cluster_id, fraction)
        cluster_gaps.setdefault(key, []).append(median(values))

    final: dict[tuple[int, str, float], list[float]] = {}
    for (budget, algorithm, cluster_id, fraction), instance_values in cluster_gaps.items():
        # Each cluster has nine communication x area variants in the core suite.
        final.setdefault((budget, algorithm, fraction), []).append(mean(instance_values))

    rows: list[dict[str, Any]] = []
    for (budget, algorithm, fraction), values in sorted(final.items()):
        ordered = sorted(values)
        q25 = ordered[max(0, math.floor(0.25 * (len(ordered) - 1)))]
        q75 = ordered[min(len(ordered) - 1, math.ceil(0.75 * (len(ordered) - 1)))]
        rows.append({
            "budget": budget, "algorithm": algorithm, "progress_fraction": fraction,
            "progress_percent": fraction * 100.0,
            "n_independent_clusters": len(values),
            "median_optimality_gap_percent": median(values),
            "mean_optimality_gap_percent": mean(values),
            "cluster_q25_optimality_gap_percent": q25,
            "cluster_q75_optimality_gap_percent": q75,
        })
    return rows

def _plot_outputs(
    out: Path, aggregated: Sequence[Mapping[str, Any]],
    performance: Sequence[Mapping[str, Any]],
    ranks: Sequence[Mapping[str, Any]],
    exact_rows: Sequence[Mapping[str, Any]],
    stability_rows: Sequence[Mapping[str, Any]],
    convergence_rows: Sequence[Mapping[str, Any]],
    budgets: Sequence[int], algorithms: Sequence[str],
) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    created: list[str] = []

    # Performance profiles: one panel per budget.
    fig, axes = plt.subplots(1, len(budgets), figsize=(6 * len(budgets), 4), squeeze=False)
    for axis, budget in zip(axes[0], budgets):
        for algorithm in algorithms:
            subset = [r for r in performance if r["budget"] == budget and r["algorithm"] == algorithm]
            if subset:
                axis.plot([r["tau"] for r in subset], [r["proportion_solved"] for r in subset], marker="o", label=algorithm)
        axis.set_xscale("log")
        axis.set_xlabel("Performance ratio threshold (tau)")
        axis.set_ylabel("Fraction of paired instances")
        axis.set_title(f"Budget: {budget} evaluations")
        axis.grid(True, alpha=0.3)
    axes[0][0].legend(fontsize="small")
    fig.tight_layout()
    target = out / "performance_profiles.png"
    fig.savefig(target, dpi=160)
    plt.close(fig)
    created.append(target.name)

    # Average ranks by graph family and budget.
    family_rows = [r for r in ranks if str(r["group"]).startswith("graph_family=")]
    if family_rows:
        families = sorted({str(r["group"]).split("=", 1)[1] for r in family_rows})
        fig, axes = plt.subplots(len(budgets), 1, figsize=(9, max(3.5, 3.2 * len(budgets))), squeeze=False)
        for axis, budget in zip(axes[:, 0], budgets):
            selected = [r for r in family_rows if r["budget"] == budget]
            x = list(range(len(families)))
            width = 0.8 / max(len(algorithms), 1)
            for j, algorithm in enumerate(algorithms):
                values = []
                for family in families:
                    row = next((r for r in selected if r["group"] == f"graph_family={family}"), None)
                    values.append(row.get(f"mean_rank__{algorithm}") if row else float("nan"))
                axis.bar([v + j * width for v in x], values, width=width, label=algorithm)
            axis.set_xticks([v + width * (len(algorithms) - 1) / 2 for v in x], families)
            axis.set_ylabel("Mean rank (lower is better)")
            axis.set_title(f"Average algorithm rank by graph family (budget {budget})")
            axis.grid(axis="y", alpha=0.25)
        axes[0][0].legend(fontsize="small", ncol=2)
        fig.tight_layout()
        target = out / "average_ranks_by_graph_family.png"
        fig.savefig(target, dpi=160)
        plt.close(fig)
        created.append(target.name)

    # Stability across independent stochastic runs (only groups with >=2 runs).
    stochastic = [r for r in stability_rows if r.get("algorithm") not in {"greedy_improvement", "fm_partitioning"} and r.get("median_cluster_mean_run_std") is not None]
    if stochastic:
        fig, ax = plt.subplots(figsize=(9, 4.5))
        for algorithm in algorithms:
            rows = [r for r in stochastic if r["algorithm"] == algorithm]
            if rows:
                ax.plot([r["budget"] for r in rows], [r["median_cluster_mean_run_std"] for r in rows], marker="o", label=algorithm)
        ax.set_xlabel("Evaluation budget")
        ax.set_ylabel("Median within-instance objective SD")
        ax.set_title("Stochastic run-to-run variability")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize="small")
        fig.tight_layout()
        target = out / "stability_by_budget.png"
        fig.savefig(target, dpi=160)
        plt.close(fig)
        created.append(target.name)

    # Exact-gap distribution for instances with proven references.
    if exact_rows:
        fig, ax = plt.subplots(figsize=(10, 5))
        plot_labels: list[str] = []
        plot_data: list[list[float]] = []
        for budget in budgets:
            for algorithm in algorithms:
                values = [float(r["optimality_gap_median_percent"]) for r in exact_rows
                          if r["budget"] == budget and r["algorithm"] == algorithm
                          and r.get("optimality_gap_median_percent") is not None]
                if values:
                    plot_labels.append(f"{algorithm}\n{budget}")
                    plot_data.append(values)
        if plot_data:
            ax.boxplot(plot_data, tick_labels=plot_labels, showfliers=False)
            ax.set_ylabel("Median optimality gap (%)")
            ax.set_title("Optimality gaps on instances with proven exact references")
            ax.tick_params(axis="x", labelrotation=35)
            ax.grid(True, axis="y", alpha=0.3)
            fig.tight_layout()
            target = out / "exact_optimality_gaps.png"
            fig.savefig(target, dpi=160)
            plt.close(fig)
            created.append(target.name)

    # Algorithm ranks stratified by communication and area profiles.
    for dimension, filename, title in (
        ("communication_profile", "average_ranks_by_communication_profile.png", "communication profile"),
        ("area_profile", "average_ranks_by_area_profile.png", "hardware-area profile"),
    ):
        group_prefix = f"{dimension}="
        groups = sorted({str(r["group"]) for r in ranks if str(r["group"]).startswith(group_prefix)})
        if not groups:
            continue
        fig, axes = plt.subplots(len(budgets), 1, figsize=(9, max(3.5, 3.2 * len(budgets))), squeeze=False)
        labels = [value.split("=", 1)[1] for value in groups]
        width = 0.8 / max(len(algorithms), 1)
        for axis, budget in zip(axes[:, 0], budgets):
            selected = [r for r in ranks if r["budget"] == budget and r["group"] in groups]
            x = list(range(len(groups)))
            for j, algorithm in enumerate(algorithms):
                values = []
                for group in groups:
                    row = next((r for r in selected if r["group"] == group), None)
                    values.append(row.get(f"mean_rank__{algorithm}") if row else float("nan"))
                axis.bar([v + j * width for v in x], values, width=width, label=algorithm)
            axis.set_xticks([v + width * (len(algorithms) - 1) / 2 for v in x], labels)
            axis.set_ylabel("Mean rank (lower is better)")
            axis.set_title(f"Average algorithm rank by {title} (budget {budget})")
            axis.grid(axis="y", alpha=0.25)
        axes[0][0].legend(fontsize="small", ncol=2)
        fig.tight_layout()
        target = out / filename
        fig.savefig(target, dpi=160)
        plt.close(fig)
        created.append(target.name)

    # Exact-reference convergence, reduced to per-instance seed medians and
    # equal-weight graph-cluster trajectories.
    if convergence_rows:
        fig, axes = plt.subplots(1, len(budgets), figsize=(6 * len(budgets), 4), squeeze=False)
        for axis, budget in zip(axes[0], budgets):
            for algorithm in algorithms:
                series = sorted(
                    (r for r in convergence_rows if r["budget"] == budget and r["algorithm"] == algorithm),
                    key=lambda r: r["progress_fraction"],
                )
                if not series:
                    continue
                x = [r["progress_percent"] for r in series]
                y = [r["median_optimality_gap_percent"] for r in series]
                lower = [r["cluster_q25_optimality_gap_percent"] for r in series]
                upper = [r["cluster_q75_optimality_gap_percent"] for r in series]
                axis.plot(x, y, marker="o", label=algorithm)
                axis.fill_between(x, lower, upper, alpha=0.12)
            axis.set_xlabel("Objective-evaluation budget consumed (%)")
            axis.set_ylabel("Median optimality gap (%)")
            axis.set_title(f"Convergence to proven optimum (budget {budget})")
            axis.grid(True, alpha=0.3)
        axes[0][0].legend(fontsize="small")
        fig.tight_layout()
        target = out / "convergence_progress.png"
        fig.savefig(target, dpi=160)
        plt.close(fig)
        created.append(target.name)

    return created


def analyze_experiment(
    run_results_path: str | Path,
    output_dir: str | Path,
    *,
    suite_root: str | Path | None = None,
    make_plots: bool = True,
    exclude_instance_ids_file: str | Path | None = None,
) -> dict[str, Any]:
    """Generate cluster-aware statistical analysis, diagnostic tables and figures.

    An optional newline-delimited instance-ID file can exclude pre-declared
    development/calibration instances from confirmatory analysis. Lines starting
    with ``#`` and blank lines are ignored. Every requested ID must occur in the
    input archive so that a stale exclusion list cannot silently go unnoticed.
    """
    try:
        import scipy  # noqa: F401
    except ImportError as error:  # pragma: no cover
        raise RuntimeError("Install analysis dependencies: pip install -e '.[analysis]'") from error

    records = load_run_records(run_results_path)
    input_record_count = len(records)
    excluded_instance_ids: set[str] = set()
    if exclude_instance_ids_file is not None:
        exclusion_path = Path(exclude_instance_ids_file)
        if not exclusion_path.is_file():
            raise FileNotFoundError(f"instance exclusion file not found: {exclusion_path}")
        excluded_instance_ids = {
            line.strip()
            for line in exclusion_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        if not excluded_instance_ids:
            raise ValueError("instance exclusion file contains no instance IDs")
        observed_instance_ids = {str(record["instance_id"]) for record in records}
        missing_exclusions = excluded_instance_ids - observed_instance_ids
        if missing_exclusions:
            preview = ", ".join(sorted(missing_exclusions)[:5])
            raise ValueError(
                f"exclusion file contains {len(missing_exclusions)} IDs absent from the archive: {preview}"
            )
        records = [
            record for record in records
            if str(record["instance_id"]) not in excluded_instance_ids
        ]
    excluded_record_count = input_record_count - len(records)
    if not any(record.get("status") == "success" for record in records):
        raise ValueError("no successful runs are available for statistical analysis after exclusions")
    algorithms_present = {str(r["algorithm"]) for r in records}
    algorithms = [a for a in ALGORITHM_ORDER if a in algorithms_present]
    algorithms.extend(sorted(algorithms_present - set(algorithms)))
    budgets = sorted({int(r["budget"]) for r in records})
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    aggregated = _aggregate_runs(records)
    _write_csv(out / "instance_algorithm_summary.csv", aggregated)
    instance_metrics, profile_instance_rows = _make_instance_metrics(aggregated, budgets, algorithms)
    _write_csv(out / "instance_relative_performance.csv", instance_metrics)
    profile_rows = _aggregate_profiles(profile_instance_rows)
    convergence_rows = _build_convergence_summary(records, budgets, algorithms)

    friedman_rows: list[dict[str, Any]] = []
    pairwise_rows: list[dict[str, Any]] = []
    rank_rows: list[dict[str, Any]] = []
    cluster_metric_rows: list[dict[str, Any]] = []
    dimensions = ("graph_family", "communication_profile", "area_profile", "n_tasks")
    cluster_counts: dict[str, int] = {}

    for budget in budgets:
        group_specs: list[tuple[str, tuple[str, Any] | None]] = [("overall", None)]
        for dimension in dimensions:
            values = sorted({r.get(dimension) for r in instance_metrics
                             if int(r["budget"]) == budget}, key=str)
            # A one-level factor adds no subgroup information (e.g. the current
            # 12-task-only pilot); do not duplicate the overall omnibus test.
            if len(values) <= 1:
                continue
            group_specs.extend((f"{dimension}={value}", (dimension, value)) for value in values)
        for label, group_filter in group_specs:
            cluster_ids, ratio_matrix, rank_matrix, meta_rows = _cluster_matrix(
                instance_metrics, budget, algorithms, group_filter
            )
            cluster_counts[f"{budget}|{label}"] = len(cluster_ids)
            if not cluster_ids:
                continue
            # Relative ratio (lower is better) is averaged within each independent
            # graph skeleton before inferential testing. The nine profile variants
            # are not treated as nine independent experimental units.
            for cluster_index, cluster_id in enumerate(cluster_ids):
                for algorithm in algorithms:
                    cluster_metric_rows.append({
                        "budget": budget, "group": label, "cluster_id": cluster_id,
                        "algorithm": algorithm,
                        "mean_relative_ratio_to_best": ratio_matrix[algorithm][cluster_index],
                        "cluster_rank": rank_matrix[algorithm][cluster_index],
                    })
            rank_row = {"budget": budget, "group": label, "n_independent_clusters": len(cluster_ids)}
            for algorithm in algorithms:
                rank_row[f"mean_rank__{algorithm}"] = mean(rank_matrix[algorithm])
            rank_rows.append(rank_row)
            # Avoid inferential testing with fewer than five independent graph
            # skeletons. Sparse family-only strata are retained descriptively.
            if len(cluster_ids) >= 5:
                row = _friedman_row(budget, label, algorithms, cluster_ids, ratio_matrix)
                row["metric"] = "mean_relative_ratio_to_best_across_paired_variants"
                row["experimental_unit"] = "paired graph skeleton (family, size, replicate)"
                friedman_rows.append(row)
                pairwise_rows.extend(_build_pairwise_tests(
                    budget, label, algorithms, cluster_ids, ratio_matrix
                ))

    # Primary pairwise family: correct the ten pairwise comparisons within each
    # pre-specified group (overall first; stratified groups are secondary).
    for budget in budgets:
        labels = sorted({str(row["group"]) for row in pairwise_rows if row.get("budget") == budget})
        for label in labels:
            indices = [i for i, row in enumerate(pairwise_rows)
                       if row.get("budget") == budget and row.get("group") == label
                       and row.get("wilcoxon_p_value") is not None]
            adjusted = _holm_adjust([float(pairwise_rows[i]["wilcoxon_p_value"]) for i in indices])
            for index, value in zip(indices, adjusted):
                pairwise_rows[index]["holm_adjusted_p_value_within_group"] = value
        # Also report a conservative sensitivity correction over every pairwise
        # test across the overall and all secondary strata for this budget.
        indices = [i for i, row in enumerate(pairwise_rows)
                   if row.get("budget") == budget and row.get("wilcoxon_p_value") is not None]
        adjusted = _holm_adjust([float(pairwise_rows[i]["wilcoxon_p_value"]) for i in indices])
        for index, value in zip(indices, adjusted):
            pairwise_rows[index]["holm_adjusted_p_value_all_groups"] = value
    # Correct the primary overall pairwise family simultaneously across budgets.
    overall_indices = [i for i, row in enumerate(pairwise_rows)
                       if row.get("group") == "overall" and row.get("wilcoxon_p_value") is not None]
    overall_adjusted = _holm_adjust([float(pairwise_rows[i]["wilcoxon_p_value"]) for i in overall_indices])
    for index, value in zip(overall_indices, overall_adjusted):
        pairwise_rows[index]["holm_adjusted_p_value_overall_all_budgets"] = value

    # Correct the family of omnibus Friedman tests for each budget. The
    # permutation-based p-value is primary for this small-sample pilot; the
    # asymptotic chi-square p-value is retained as a sensitivity reference.
    for budget in budgets:
        indices = [i for i, row in enumerate(friedman_rows)
                   if row.get("budget") == budget and row.get("permutation_p_value") is not None]
        adjusted = _holm_adjust([float(friedman_rows[i]["permutation_p_value"]) for i in indices])
        for index, value in zip(indices, adjusted):
            friedman_rows[index]["holm_adjusted_permutation_p_value"] = value
        asymptotic_indices = [i for i, row in enumerate(friedman_rows)
                              if row.get("budget") == budget and row.get("p_value") is not None]
        asymptotic_adjusted = _holm_adjust(
            [float(friedman_rows[i]["p_value"]) for i in asymptotic_indices]
        )
        for index, value in zip(asymptotic_indices, asymptotic_adjusted):
            friedman_rows[index]["holm_adjusted_asymptotic_p_value"] = value
        # Backwards-compatible alias now denotes the primary permutation result.
        for index, row in enumerate(friedman_rows):
            if row.get("budget") == budget:
                row["holm_adjusted_p_value"] = row.get("holm_adjusted_permutation_p_value")

    # Exact optimality gaps are descriptive and available only where proven references exist.
    exact_rows: list[dict[str, Any]] = []
    for row in aggregated:
        if row.get("optimality_gap_median_percent") is not None:
            exact_rows.append({
                "budget": row["budget"], "algorithm": row["algorithm"],
                "graph_family": row["graph_family"], "communication_profile": row["communication_profile"],
                "area_profile": row["area_profile"], "n_tasks": row["n_tasks"],
                "instance_id": row["instance_id"], "cluster_id": row["cluster_id"],
                "optimality_gap_median_percent": row["optimality_gap_median_percent"],
                "reference_reach_rate": row["reference_reach_rate"],
            })

    # Run-to-run variability: first summarize within each instance, then by graph cluster.
    stability_raw: list[dict[str, Any]] = []
    for row in aggregated:
        if row.get("objective_std") is not None:
            stability_raw.append({
                "instance_id": row["instance_id"], "cluster_id": row["cluster_id"],
                "algorithm": row["algorithm"], "budget": row["budget"],
                "run_std": row["objective_std"],
                "run_cv_percent": (
                    100.0 * float(row["objective_std"]) / abs(float(row["objective_mean"]))
                    if row.get("objective_mean") not in (None, 0) else None
                ),
                "n_runs": row["n_successful"],
            })
    stability_groups: dict[tuple[str, int], dict[str, list[float]]] = {}
    for row in stability_raw:
        key = (str(row["algorithm"]), int(row["budget"]))
        cluster_values = stability_groups.setdefault(key, {})
        cluster_values.setdefault(str(row["cluster_id"]), []).append(float(row["run_std"]))
    stability_rows: list[dict[str, Any]] = []
    for (algorithm, budget), cluster_map in sorted(stability_groups.items()):
        cluster_sds = [mean(values) for values in cluster_map.values()]
        cluster_cvs: list[float] = []
        cv_by_cluster: dict[str, list[float]] = {}
        for item in stability_raw:
            if item["algorithm"] == algorithm and int(item["budget"]) == budget and item.get("run_cv_percent") is not None:
                cv_by_cluster.setdefault(str(item["cluster_id"]), []).append(float(item["run_cv_percent"]))
        cluster_cvs = [mean(values) for values in cv_by_cluster.values()]
        stability_rows.append({
            "algorithm": algorithm, "budget": budget, "n_independent_clusters": len(cluster_sds),
            "median_cluster_mean_run_std": median(cluster_sds) if cluster_sds else None,
            "mean_cluster_mean_run_std": mean(cluster_sds) if cluster_sds else None,
            "median_cluster_mean_run_cv_percent": median(cluster_cvs) if cluster_cvs else None,
        })

    # Compare low/high budget improvement per instance, then collapse to independent graph clusters.
    budget_effects: list[dict[str, Any]] = []
    if len(budgets) >= 2:
        low, high = budgets[0], budgets[-1]
        for algorithm in algorithms:
            low_map = {r["instance_id"]: r for r in aggregated
                       if r["algorithm"] == algorithm and int(r["budget"]) == low
                       and r.get("objective_median") is not None and r.get("run_success_rate") == 1.0}
            high_map = {r["instance_id"]: r for r in aggregated
                        if r["algorithm"] == algorithm and int(r["budget"]) == high
                        and r.get("objective_median") is not None and r.get("run_success_rate") == 1.0}
            by_cluster: dict[str, list[float]] = {}
            for instance_id in sorted(set(low_map) & set(high_map)):
                low_value = float(low_map[instance_id]["objective_median"])
                high_value = float(high_map[instance_id]["objective_median"])
                improvement = 100.0 * (low_value - high_value) / max(abs(low_value), 1e-12)
                by_cluster.setdefault(str(low_map[instance_id]["cluster_id"]), []).append(improvement)
            improvements = [mean(values) for values in by_cluster.values()]
            p_value: float | None = None
            if len(improvements) >= 2:
                from scipy.stats import wilcoxon
                if all(abs(x) <= 1e-12 for x in improvements):
                    p_value = 1.0
                else:
                    p_value = float(wilcoxon(improvements, alternative="greater", method="auto").pvalue)
            budget_effects.append({
                "algorithm": algorithm, "low_budget": low, "high_budget": high,
                "n_independent_clusters": len(improvements),
                "median_cluster_improvement_percent": median(improvements) if improvements else None,
                "mean_cluster_improvement_percent": mean(improvements) if improvements else None,
                "fraction_clusters_improved": sum(x > 1e-12 for x in improvements) / len(improvements) if improvements else None,
                "wilcoxon_one_sided_p_value": p_value,
            })
        tested = [i for i, row in enumerate(budget_effects) if row.get("wilcoxon_one_sided_p_value") is not None]
        adjusted = _holm_adjust([float(budget_effects[i]["wilcoxon_one_sided_p_value"]) for i in tested])
        for index, value in zip(tested, adjusted):
            budget_effects[index]["holm_adjusted_p_value"] = value

    feature_corr_rows: list[dict[str, Any]] = []
    feature_table: dict[str, dict[str, Any]] = {}
    if suite_root is not None:
        feature_table = _load_feature_table(suite_root)
        feature_corr_rows = _build_feature_correlations(instance_metrics, feature_table, budgets, algorithms)

    _write_csv(out / "friedman_tests.csv", friedman_rows)
    _write_csv(out / "pairwise_wilcoxon_tests.csv", pairwise_rows)
    _write_csv(out / "average_ranks.csv", rank_rows)
    _write_csv(out / "cluster_level_relative_performance.csv", cluster_metric_rows)
    _write_csv(out / "performance_profiles.csv", profile_rows)
    _write_csv(out / "convergence_summary.csv", convergence_rows)
    _write_csv(out / "exact_optimality_gaps.csv", exact_rows)
    _write_csv(out / "stability_by_instance.csv", stability_raw)
    _write_csv(out / "stability_summary.csv", stability_rows)
    _write_csv(out / "budget_effects.csv", budget_effects)
    if feature_corr_rows:
        _write_csv(out / "feature_correlations_exploratory.csv", feature_corr_rows)

    plots: list[str] = []
    if make_plots:
        plots = _plot_outputs(out, aggregated, profile_rows, rank_rows, exact_rows, stability_rows,
                              convergence_rows, budgets, algorithms)

    report = {
        "analysis_version": "research-analysis-v1.2",
        "run_results_path": str(Path(run_results_path).resolve()),
        "n_input_records": input_record_count,
        "n_raw_records": len(records),
        "n_excluded_records": excluded_record_count,
        "n_excluded_instance_ids": len(excluded_instance_ids),
        "excluded_instance_ids_file": (
            str(Path(exclude_instance_ids_file).resolve())
            if exclude_instance_ids_file is not None else None
        ),
        "n_successful_records": sum(record.get("status") == "success" for record in records),
        "n_failed_records": sum(record.get("status") != "success" for record in records),
        "algorithms": algorithms,
        "budgets": budgets,
        "n_instance_algorithm_budget_groups": len(aggregated),
        "n_complete_paired_instances_by_budget": {
            str(budget): len(_complete_matrix(aggregated, budget, algorithms)[0]) for budget in budgets
        },
        "n_independent_graph_clusters_by_group": cluster_counts,
        "n_friedman_tests": len(friedman_rows),
        "n_pairwise_tests": len(pairwise_rows),
        "n_exact_reference_groups": len(exact_rows),
        "n_convergence_summary_rows": len(convergence_rows),
        "suite_features_loaded": bool(feature_table),
        "n_feature_correlations": len(feature_corr_rows),
        "plots": plots,
        "methodology": {
            "instance_exclusion": (
                "explicit newline-delimited instance IDs excluded before aggregation"
                if exclude_instance_ids_file is not None else "no instance exclusions"
            ),
            "instance_aggregation": "median objective across successful stochastic runs per instance/algorithm/budget",
            "experimental_unit": "paired graph skeleton, keyed by family, task count and replicate; communication/area variants are collapsed within cluster",
            "cluster_completeness": "all nine core-suite profile variants (or all three variants in communication/area strata) must be complete",
            "minimum_inferential_clusters": 5,
            "omnibus_test": "Friedman statistic on cluster-level mean relative objective ratios; primary p-value from 50,000 within-cluster algorithm-label permutations, with asymptotic chi-square p-value retained as a sensitivity reference",
            "omnibus_permutation_seed": "deterministic SHA-256-derived seed from budget, group, algorithm order and sample size",
            "posthoc_test": "two-sided paired Wilcoxon signed-rank on cluster-level relative ratios (SciPy auto method; exact for eligible small samples)",
            "multiplicity": "Holm correction within each pairwise group; overall pairs are additionally corrected jointly across budgets; a conservative all-groups correction is also reported; omnibus tests are corrected across all strata within budget",
            "effect_size": "Wilcoxon matched-pairs rank-biserial correlation; positive A-minus-B indicates A tends to be worse",
            "performance_profile": "descriptive instance-level objective ratio to best compared algorithm; not an inferential sample",
            "feature_correlations": "exploratory cluster-level Spearman associations; not causal",
        },
    }
    (out / "analysis_report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (out / "ANALYSIS_NOTES.md").write_text(_analysis_notes(report, friedman_rows, pairwise_rows, budget_effects), encoding="utf-8")
    return report

def _analysis_notes(
    report: Mapping[str, Any], friedman_rows: Sequence[Mapping[str, Any]],
    pairwise_rows: Sequence[Mapping[str, Any]], budget_effects: Sequence[Mapping[str, Any]],
) -> str:
    lines = [
        "# Statistical analysis notes", "",
        "## Scope", "",
        f"- Raw records analyzed: {report['n_raw_records']} ({report['n_successful_records']} successful, {report['n_failed_records']} failed).",
        f"- Excluded before analysis: {report.get('n_excluded_records', 0)} records across {report.get('n_excluded_instance_ids', 0)} instance IDs.",
        f"- Algorithms: {', '.join(report['algorithms'])}.",
        f"- Evaluation budgets: {', '.join(str(x) for x in report['budgets'])}.",
        "- Primary inferential unit: paired graph skeleton (family, task count, replicate); the communication x area variants are collapsed within skeleton to avoid pseudoreplication.",
        "", "## Interpretation safeguards", "",
        "- A significant Friedman result only indicates that at least one algorithm differs; inspect corrected paired post-hoc tests and effect sizes.",
        "- Primary Friedman p-values use 50,000 within-graph-cluster algorithm-label permutations (Monte Carlo plus-one correction); asymptotic chi-square p-values are retained as a sensitivity reference. Holm correction is applied across omnibus strata within each budget.",
        "- Inferential tests are suppressed for strata with fewer than five independent graph skeletons; those strata remain descriptive. In this 12-task pilot, each graph-family stratum has only two independent skeletons.",
        "- A non-significant result is not proof of equivalence.",
        "- Instances sharing a graph skeleton are treated as paired profile variants, not independent samples; all nine profile variants are collapsed to one graph-cluster observation (three in communication/area strata).",
        "- Performance profiles are descriptive at the frozen-instance level and relative to the best method among the algorithms included; changing that set changes the profile.",
        "- Exact optimality gaps are available only for instances with proven references (the current archive covers 12-task instances).",
        "- Runtime is machine-dependent and should remain secondary unless the machine and load are controlled.",
        "- Feature correlations are exploratory and computed after collapsing to graph clusters; they are associations, not causal effects.",
        "- This Track A objective is additive cost plus cut-edge penalty, not end-to-end makespan or a deployment-calibrated hardware model.",
        "", "## Omnibus tests significant after Holm correction (adjusted p < 0.05)", "",
    ]
    significant = [r for r in friedman_rows if r.get("holm_adjusted_p_value") is not None and float(r["holm_adjusted_p_value"]) < 0.05]
    if significant:
        for row in significant:
            lines.append(
                f"- Budget {row['budget']}, {row['group']}: Friedman statistic={row['friedman_statistic']:.4g}, "
                f"permutation p={row['permutation_p_value']:.4g}, "
                f"Holm-adjusted permutation p={row['holm_adjusted_permutation_p_value']:.4g}, "
                f"asymptotic chi-square p={row['p_value']:.4g}, Kendall W={row.get('kendall_w')}."
            )
    else:
        lines.append("- None in the analyzed data.")
    primary_pairwise = [r for r in pairwise_rows
                        if r.get("group") == "overall"
                        and r.get("holm_adjusted_p_value_within_group") is not None
                        and float(r["holm_adjusted_p_value_within_group"]) < 0.05]
    lines.extend(["", "## Overall paired post-hoc comparisons", "", "Within-budget Holm p-values are shown alongside a stricter correction across all 20 overall comparisons over both budgets.", ""])
    if primary_pairwise:
        for row in primary_pairwise:
            better = row["algorithm_b"] if float(row["median_relative_ratio_difference_a_minus_b"]) > 0 else row["algorithm_a"]
            lines.append(
                f"- At budget {row['budget']}, {better} has lower cluster-level relative regret "
                f"than its paired comparator ({row['algorithm_a']} vs {row['algorithm_b']}): "
                f"within-budget/group adjusted p={row['holm_adjusted_p_value_within_group']:.4g}; "
                f"across-overall-budgets adjusted p="
                f"{row.get('holm_adjusted_p_value_overall_all_budgets', float('nan')):.4g}; "
                f"rank-biserial A-minus-B={row['rank_biserial_a_minus_b']:.3f}."
            )
    else:
        lines.append("- No overall pairwise comparison passed the within-family Holm correction.")
    lines.append("- The more conservative correction across all subgroup and overall pairwise tests is available in `pairwise_wilcoxon_tests.csv` as `holm_adjusted_p_value_all_groups`.")
    lines.extend(["", "## Budget effects", ""])
    if budget_effects:
        for row in budget_effects:
            lines.append(
                f"- {row['algorithm']}: median improvement from {row['low_budget']} to {row['high_budget']} "
                f"evaluations = {row['median_cluster_improvement_percent'] if row['median_cluster_improvement_percent'] is not None else 'n/a'}%."
            )
    else:
        lines.append("- Only one evaluation budget was present; no budget-response analysis was possible.")
    lines.extend(["", "## Reproducibility", "", "See `analysis_report.json` for the method metadata and the CSV files for complete results.", ""])
    return "\n".join(lines)
