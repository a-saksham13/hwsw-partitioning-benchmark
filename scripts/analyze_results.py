#!/usr/bin/env python3
"""Rebuild consolidated HW/SW partitioning benchmark tables from raw ZIP archives.

Inputs are the three original archives:
  * m5_results.zip
  * m6_results(1).zip
  * m6_tabu_results.zip

The script streams JSONL members directly from ZIPs; it does not require the
large combined JSONL archives. Outputs are compact CSV/JSON files used by the
plotting script and consolidated report.

Dependencies: pandas, numpy, scipy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ALGORITHM_ORDER = [
    "random_search",
    "simulated_annealing",
    "genetic_algorithm",
    "binary_pso",
    "greedy_improvement",
    "tabu_search",
    "fm_partitioning",
    "iterated_hill_climbing",
    "tabu_search_diversified",
]
BUDGETS = {12: [120, 300], 40: [400, 1000], 100: [1000, 2500]}
EXPECTED_SOURCE_ALGORITHMS = {
    "M5": {"random_search", "simulated_annealing", "genetic_algorithm", "binary_pso", "greedy_improvement"},
    "M6": {"tabu_search", "fm_partitioning", "iterated_hill_climbing"},
    "M6.1": {"tabu_search_diversified"},
}
EXPECTED_RECORDS = {"M5": 163350, "M6": 82350, "M6.1": 40500}
SCHEMA_COLUMNS = [
    "source", "batch", "algorithm", "algorithm_kind", "n_tasks", "instance_id",
    "instance_sha256", "graph_family", "replicate", "communication_profile", "area_profile",
    "budget", "run_index", "seed", "status", "feasible", "evaluations_used", "objective",
    "execution_cost", "communication_cost", "hardware_area", "hardware_area_limit",
    "runtime_seconds", "candidate_feasibility_rate", "assignment_bits", "reference_objective",
    "optimality_gap_percent", "reached_proven_optimum", "parameters",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_batch_members(zf: zipfile.ZipFile) -> list[tuple[str, str, str]]:
    """Return (batch_dir, metadata_member, jsonl_member) tuples."""
    names = set(zf.namelist())
    jsonl_members = sorted(n for n in names if n.endswith("run_results.jsonl"))
    out = []
    for member in jsonl_members:
        parent = member.rsplit("/", 1)[0]
        metadata = f"{parent}/experiment_metadata.json"
        if metadata not in names:
            raise ValueError(f"Missing metadata beside {member}")
        out.append((parent, metadata, member))
    return out


def read_records_from_zip(zip_path: Path, source: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    records: list[dict[str, Any]] = []
    metas: list[dict[str, Any]] = []
    with zipfile.ZipFile(zip_path) as zf:
        for batch_dir, metadata_member, jsonl_member in find_batch_members(zf):
            meta = json.loads(zf.read(metadata_member))
            cfg = meta.get("config", {})
            metas.append({
                "source": source,
                "batch": batch_dir,
                "metadata_status": meta.get("status"),
                "metadata_records": int(meta.get("n_run_records", -1)),
                "metadata_failures": int(meta.get("n_failed_runs", -1)),
                "algorithms": ";".join(cfg.get("algorithms", [])),
                "budgets": ";".join(map(str, cfg.get("budgets_objective_evaluations", []))),
                "n_selected_instances": int(cfg.get("n_selected_instances", -1)),
                "n_runs_stochastic": int(cfg.get("n_runs_per_stochastic_algorithm", -1)),
                "base_seed": cfg.get("base_seed"),
                "suite_manifest_sha256": cfg.get("suite_manifest_sha256"),
                "reference_file_sha256": cfg.get("reference_file_sha256"),
                "package_version": meta.get("environment", {}).get("package_version"),
                "platform": meta.get("environment", {}).get("platform"),
                "processor": meta.get("environment", {}).get("processor"),
                "logical_cpu_count": meta.get("environment", {}).get("logical_cpu_count"),
                "python_version": meta.get("environment", {}).get("python_version"),
            })
            parsed = 0
            with zf.open(jsonl_member, "r") as raw:
                for line_no, line in enumerate(raw, 1):
                    if not line.strip():
                        continue
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"Invalid JSON in {zip_path}:{jsonl_member}:{line_no}: {exc}") from exc
                    row = {k: r.get(k) for k in SCHEMA_COLUMNS if k not in {"source", "batch"}}
                    row["source"] = source
                    row["batch"] = batch_dir
                    records.append(row)
                    parsed += 1
            if parsed != int(meta.get("n_run_records", parsed)):
                raise ValueError(
                    f"Record count mismatch in {zip_path}:{batch_dir}; metadata={meta.get('n_run_records')}, parsed={parsed}"
                )
    return records, metas


def holm_adjust(p_values: Iterable[float]) -> np.ndarray:
    p = np.asarray(list(p_values), dtype=float)
    if len(p) == 0:
        return p
    order = np.argsort(p)
    adjusted = np.empty(len(p), dtype=float)
    running = 0.0
    m = len(p)
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * p[idx])
        adjusted[idx] = min(1.0, running)
    return adjusted


def friedman_permutation(rank_matrix: np.ndarray, n_permutations: int, seed: int) -> tuple[float, float, float]:
    """Within-block label permutation test on cluster-averaged algorithm ranks."""
    values = np.asarray(rank_matrix, dtype=float)
    n_blocks, n_algorithms = values.shape
    mean_ranks = values.mean(axis=0)
    q_obs = (12.0 * n_blocks / (n_algorithms * (n_algorithms + 1))) * np.square(mean_ranks).sum() - 3.0 * n_blocks * (n_algorithms + 1)
    rng = np.random.default_rng(seed)
    exceed = 0
    chunk_size = 2000
    for start in range(0, n_permutations, chunk_size):
        count = min(chunk_size, n_permutations - start)
        # Permute algorithm labels independently within each independent graph skeleton.
        order = np.argsort(rng.random((count, n_blocks, n_algorithms)), axis=2)
        permuted = np.take_along_axis(np.broadcast_to(values, (count, n_blocks, n_algorithms)), order, axis=2)
        perm_mean = permuted.mean(axis=1)
        q_perm = (12.0 * n_blocks / (n_algorithms * (n_algorithms + 1))) * np.square(perm_mean).sum(axis=1) - 3.0 * n_blocks * (n_algorithms + 1)
        exceed += int(np.count_nonzero(q_perm >= q_obs - 1e-12))
    p_value = (exceed + 1) / (n_permutations + 1)
    kendall_w = q_obs / (n_blocks * (n_algorithms - 1)) if n_blocks > 1 else math.nan
    return float(q_obs), float(p_value), float(kendall_w)


def paired_wilcoxon(a: Iterable[float], b: Iterable[float]) -> tuple[float, float, int]:
    x = np.asarray(list(a), dtype=float)
    y = np.asarray(list(b), dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    d = x[mask] - y[mask]
    if len(d) == 0 or np.all(np.abs(d) < 1e-15):
        return 0.0, 1.0, len(d)
    # For these small paired cluster samples, SciPy's automatic selection uses
    # an exact Wilcoxon distribution when its assumptions permit it.
    result = wilcoxon(x[mask], y[mask], alternative="two-sided", zero_method="wilcox", method="auto")
    return float(result.statistic), float(result.pvalue), len(d)


def cluster_bootstrap_ci(values: Iterable[float], seed: int, n_boot: int = 20000) -> tuple[float, float]:
    x = np.asarray(list(values), dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    means = x[idx].mean(axis=1)
    return tuple(float(v) for v in np.quantile(means, [0.025, 0.975]))


def make_outputs(df: pd.DataFrame, metadata: pd.DataFrame, archive_info: list[dict[str, Any]], out_dir: Path, permutations: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Type normalization and canonical graph-skeleton identifier.
    for col in ["n_tasks", "replicate", "budget", "run_index", "evaluations_used"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["n_tasks"] = df.n_tasks.astype(int)
    df["replicate"] = df.replicate.astype(int)
    df["budget"] = df.budget.astype(int)
    df["run_index"] = df.run_index.astype(int)
    df["skeleton_id"] = df.graph_family.astype(str) + "|n" + df.n_tasks.astype(str) + "|r" + df.replicate.map(lambda v: f"{v:02d}")
    df["heldout"] = df.replicate.ne(0)

    # Validation tables.
    validation_rows = []
    for source in ["M5", "M6", "M6.1"]:
        x = df[df.source == source]
        keys = ["n_tasks", "instance_id", "algorithm", "budget", "run_index"]
        duplicates = int(x.duplicated(keys).sum())
        validation_rows.append({
            "source": source,
            "records": len(x),
            "expected_records": EXPECTED_RECORDS[source],
            "record_count_matches": len(x) == EXPECTED_RECORDS[source],
            "failed_records": int((x.status != "success").sum()),
            "infeasible_final_records": int((x.feasible != True).sum()),
            "budget_overruns": int((x.evaluations_used > x.budget).sum()),
            "duplicate_run_keys": duplicates,
            "unique_instances": x.instance_id.nunique(),
            "algorithms": ";".join(sorted(x.algorithm.unique())),
        })
    validation = pd.DataFrame(validation_rows)

    # Verify instance hashes, suite identities, per-instance coverage, and stochastic seed pairing.
    instance_hash_counts = df.groupby(["n_tasks", "instance_id"]).instance_sha256.nunique()
    hash_consistent = bool((instance_hash_counts == 1).all())
    all_suite_hashes = metadata.suite_manifest_sha256.dropna().unique().tolist()
    suite_hash_consistent = len(all_suite_hashes) == 1
    coverage_rows = []
    for n in [12, 40, 100]:
        instances = df[df.n_tasks == n][["instance_id", "skeleton_id", "replicate", "graph_family"]].drop_duplicates()
        coverage_rows.append({
            "n_tasks": n,
            "instances": len(instances),
            "independent_skeletons": instances.skeleton_id.nunique(),
            "heldout_instances_after_r00_exclusion": int((instances.replicate != 0).sum()),
            "heldout_skeletons_after_r00_exclusion": instances.loc[instances.replicate != 0, "skeleton_id"].nunique(),
            "families": ";".join(sorted(instances.graph_family.unique())),
        })
    coverage = pd.DataFrame(coverage_rows)

    # Run-level summary for each instance/algorithm/budget.
    agg_rows = []
    group_cols = ["n_tasks", "instance_id", "skeleton_id", "graph_family", "replicate", "communication_profile", "area_profile", "budget", "algorithm"]
    for key, g in df.groupby(group_cols, sort=False):
        row = dict(zip(group_cols, key))
        objectives = g.objective.astype(float)
        row.update({
            "n_runs": len(g),
            "algorithm_kind": str(g.algorithm_kind.iloc[0]),
            "median_objective": float(objectives.median()),
            "mean_objective": float(objectives.mean()),
            "std_objective": float(objectives.std(ddof=1)) if len(g) > 1 else 0.0,
            "median_runtime_seconds": float(g.runtime_seconds.astype(float).median()),
            "mean_runtime_seconds": float(g.runtime_seconds.astype(float).mean()),
            "median_evaluations_used": float(g.evaluations_used.astype(float).median()),
            "mean_evaluations_used": float(g.evaluations_used.astype(float).mean()),
            "mean_candidate_feasibility_rate": float(g.candidate_feasibility_rate.astype(float).mean()),
            "unique_assignments": int(g.assignment_bits.nunique()),
            "mean_optimality_gap_percent": float(g.optimality_gap_percent.astype(float).mean()) if g.optimality_gap_percent.notna().any() else np.nan,
            "median_optimality_gap_percent": float(g.optimality_gap_percent.astype(float).median()) if g.optimality_gap_percent.notna().any() else np.nan,
            "reference_reach_rate": float(g.reached_proven_optimum.astype("boolean").fillna(False).astype(bool).mean()) if g.reached_proven_optimum.notna().any() else np.nan,
        })
        agg_rows.append(row)
    instance_alg = pd.DataFrame(agg_rows)
    instance_alg.to_csv(out_dir / "instance_algorithm_summary.csv", index=False)

    # Held-out nine-algorithm comparison: median objective -> within-instance ranks and ratios.
    held = instance_alg[instance_alg.replicate != 0].copy()
    matrix = held.pivot_table(index=["n_tasks", "budget", "instance_id", "skeleton_id"], columns="algorithm", values="median_objective", aggfunc="first")
    missing_algorithms = sorted(set(ALGORITHM_ORDER) - set(matrix.columns))
    if missing_algorithms:
        raise ValueError(f"Missing expected algorithms in merged sources: {missing_algorithms}")
    matrix = matrix[ALGORITHM_ORDER]
    instance_ranks = matrix.rank(axis=1, method="average", ascending=True)
    instance_best = matrix.min(axis=1)
    ratios = matrix.div(instance_best, axis=0)
    rank_long = instance_ranks.rename_axis(columns="algorithm").stack().rename("instance_rank").reset_index()
    ratio_long = ratios.rename_axis(columns="algorithm").stack().rename("relative_ratio_to_best").reset_index()
    instance_perf = rank_long.merge(ratio_long, on=["n_tasks", "budget", "instance_id", "skeleton_id", "algorithm"])
    instance_perf.to_csv(out_dir / "heldout_instance_performance.csv", index=False)
    cluster_perf = instance_perf.groupby(["n_tasks", "budget", "skeleton_id", "algorithm"], as_index=False).agg(
        mean_instance_rank=("instance_rank", "mean"),
        mean_relative_ratio_to_best=("relative_ratio_to_best", "mean"),
    )
    cluster_perf.to_csv(out_dir / "heldout_cluster_performance.csv", index=False)
    rank_summary = cluster_perf.groupby(["n_tasks", "budget", "algorithm"], as_index=False).agg(
        mean_cluster_rank=("mean_instance_rank", "mean"),
        sd_cluster_rank=("mean_instance_rank", "std"),
        median_cluster_rank=("mean_instance_rank", "median"),
        mean_relative_ratio_to_best=("mean_relative_ratio_to_best", "mean"),
        median_relative_ratio_to_best=("mean_relative_ratio_to_best", "median"),
    )
    rank_summary.to_csv(out_dir / "heldout_overall_ranks.csv", index=False)

    # Omnibus within-skeleton label permutation and pairwise cluster-level Wilcoxon tests.
    omnibus_rows = []
    pair_rows = []
    for (n, budget), sub in cluster_perf.groupby(["n_tasks", "budget"], sort=True):
        rank_mat = sub.pivot(index="skeleton_id", columns="algorithm", values="mean_instance_rank").reindex(columns=ALGORITHM_ORDER)
        ratio_mat = sub.pivot(index="skeleton_id", columns="algorithm", values="mean_relative_ratio_to_best").reindex(columns=ALGORITHM_ORDER)
        q, p, w = friedman_permutation(rank_mat.to_numpy(), permutations, seed=20261111 + int(n) + int(budget))
        omnibus_rows.append({
            "n_tasks": int(n), "budget": int(budget), "independent_skeletons": len(rank_mat),
            "n_algorithms": len(ALGORITHM_ORDER), "friedman_rank_statistic": q,
            "permutation_p_value": p, "kendall_w": w,
        })
        for i, a in enumerate(ALGORITHM_ORDER):
            for b in ALGORITHM_ORDER[i+1:]:
                stat, p_pair, n_pair = paired_wilcoxon(ratio_mat[a].to_numpy(), ratio_mat[b].to_numpy())
                delta = ratio_mat[a].to_numpy() - ratio_mat[b].to_numpy()
                pair_rows.append({
                    "n_tasks": int(n), "budget": int(budget), "algorithm_a": a, "algorithm_b": b,
                    "wilcoxon_statistic": stat, "raw_p_value": p_pair, "paired_skeletons": n_pair,
                    "mean_relative_ratio_difference_a_minus_b": float(np.mean(delta)),
                    "median_relative_ratio_difference_a_minus_b": float(np.median(delta)),
                    "a_better_skeletons": int(np.sum(delta < -1e-12)),
                    "ties": int(np.sum(np.abs(delta) <= 1e-12)),
                    "b_better_skeletons": int(np.sum(delta > 1e-12)),
                })
    omnibus = pd.DataFrame(omnibus_rows)
    omnibus["holm_p_across_six_overall_tests"] = holm_adjust(omnibus.permutation_p_value)
    omnibus.to_csv(out_dir / "heldout_overall_omnibus_tests.csv", index=False)
    pairs = pd.DataFrame(pair_rows)
    pairs["holm_p_within_stratum_36_pairs"] = np.nan
    for _, idx in pairs.groupby(["n_tasks", "budget"]).groups.items():
        pairs.loc[idx, "holm_p_within_stratum_36_pairs"] = holm_adjust(pairs.loc[idx, "raw_p_value"])
    pairs["holm_p_global_216_pairs"] = holm_adjust(pairs.raw_p_value)
    pairs.to_csv(out_dir / "heldout_pairwise_tests.csv", index=False)

    # Profile sensitivity and family-level descriptive ranks.
    prof_rows = []
    for dim in ["communication_profile", "area_profile", "graph_family"]:
        prof = held.pivot_table(index=["n_tasks", "budget", "instance_id", "skeleton_id", dim], columns="algorithm", values="median_objective", aggfunc="first")[ALGORITHM_ORDER]
        prof_ranks = prof.rank(axis=1, method="average", ascending=True)
        tmp = prof_ranks.rename_axis(columns="algorithm").stack().rename("rank").reset_index()
        tmp = tmp.merge(held[["n_tasks", "budget", "instance_id", "skeleton_id", dim]].drop_duplicates(), on=["n_tasks", "budget", "instance_id", "skeleton_id", dim])
        # Average conditions within skeleton before summarizing. For family, this gives four held-out skeletons/family.
        cl = tmp.groupby(["n_tasks", "budget", "skeleton_id", dim, "algorithm"], as_index=False)["rank"].mean()
        sm = cl.groupby(["n_tasks", "budget", dim, "algorithm"], as_index=False)["rank"].mean()
        sm.insert(0, "profile_dimension", dim)
        prof_rows.append(sm)
    profile_ranks = pd.concat(prof_rows, ignore_index=True)
    profile_ranks.to_csv(out_dir / "heldout_profile_ranks.csv", index=False)

    # Direct original-vs-diversified Tabu Search paired comparison, held-out skeletons only.
    tabu = df[df.algorithm.isin(["tabu_search", "tabu_search_diversified"]) & (df.replicate != 0)].copy()
    keys = ["n_tasks", "instance_id", "skeleton_id", "budget", "run_index"]
    old = tabu[tabu.algorithm == "tabu_search"].rename(columns={
        "seed": "seed_original", "objective": "objective_original", "runtime_seconds": "runtime_original",
        "evaluations_used": "evaluations_original", "assignment_bits": "assignment_original",
    })[keys + ["seed_original", "objective_original", "runtime_original", "evaluations_original", "assignment_original"]]
    new = tabu[tabu.algorithm == "tabu_search_diversified"].rename(columns={
        "seed": "seed_diversified", "objective": "objective_diversified", "runtime_seconds": "runtime_diversified",
        "evaluations_used": "evaluations_diversified", "assignment_bits": "assignment_diversified",
    })[keys + ["seed_diversified", "objective_diversified", "runtime_diversified", "evaluations_diversified", "assignment_diversified"]]
    paired = old.merge(new, on=keys, how="inner", validate="one_to_one")
    paired["seed_equal"] = paired.seed_original.eq(paired.seed_diversified)
    paired["improvement_percent"] = (paired.objective_original - paired.objective_diversified) / paired.objective_original.abs().clip(lower=1e-12) * 100.0
    paired["runtime_ratio_new_over_old"] = paired.runtime_diversified / paired.runtime_original.replace(0, np.nan)
    paired["evaluation_delta_new_minus_old"] = paired.evaluations_diversified - paired.evaluations_original
    paired.to_csv(out_dir / "tabu_paired_run_comparisons.csv", index=False)
    # Equal-weight runs within instance and nine conditions within skeleton.
    instance_tabu = paired.groupby(["n_tasks", "budget", "instance_id", "skeleton_id"], as_index=False).agg(
        instance_mean_improvement_percent=("improvement_percent", "mean"),
        instance_median_improvement_percent=("improvement_percent", "median"),
        instance_runtime_ratio=("runtime_ratio_new_over_old", "median"),
        paired_runs=("improvement_percent", "size"),
        seed_equal_fraction=("seed_equal", "mean"),
    )
    skeleton_tabu = instance_tabu.groupby(["n_tasks", "budget", "skeleton_id"], as_index=False).agg(
        mean_improvement_percent=("instance_mean_improvement_percent", "mean"),
        median_instance_improvement_percent=("instance_median_improvement_percent", "median"),
        median_runtime_ratio=("instance_runtime_ratio", "median"),
        paired_runs=("paired_runs", "sum"),
        seed_equal_fraction=("seed_equal_fraction", "mean"),
    )
    direct_rows = []
    for (n, budget), g in skeleton_tabu.groupby(["n_tasks", "budget"]):
        vals = g.mean_improvement_percent.to_numpy()
        stat, p, nn = paired_wilcoxon(vals, np.zeros_like(vals))
        ci_low, ci_high = cluster_bootstrap_ci(vals, seed=7000+int(n)+int(budget))
        r0 = paired[(paired.n_tasks == n) & (paired.budget == budget)]
        direct_rows.append({
            "n_tasks": int(n), "budget": int(budget), "heldout_skeletons": nn,
            "heldout_instances": int(r0.instance_id.nunique()), "paired_run_records": len(r0),
            "seed_equal_fraction": float(r0.seed_equal.mean()),
            "mean_skeleton_improvement_percent": float(np.mean(vals)),
            "median_skeleton_improvement_percent": float(np.median(vals)),
            "bootstrap_95ci_low_percent": ci_low, "bootstrap_95ci_high_percent": ci_high,
            "skeletons_diversified_better": int(np.sum(vals > 1e-12)),
            "skeletons_original_better": int(np.sum(vals < -1e-12)),
            "skeletons_tied": int(np.sum(np.abs(vals) <= 1e-12)),
            "wilcoxon_statistic": stat, "raw_p_value": p,
            "median_runtime_ratio_new_over_old": float(g.median_runtime_ratio.median()),
        })
    direct = pd.DataFrame(direct_rows).sort_values(["n_tasks", "budget"])
    direct["holm_p_across_six_tabu_comparisons"] = holm_adjust(direct.raw_p_value)
    direct.to_csv(out_dir / "tabu_direct_comparison_heldout.csv", index=False)
    skeleton_tabu.to_csv(out_dir / "tabu_direct_comparison_by_skeleton.csv", index=False)

    # Assignment diversity of old/new Tabu implementations across 30 runs.
    diversity_rows = []
    for alg in ["tabu_search", "tabu_search_diversified"]:
        x = df[(df.algorithm == alg) & (df.replicate != 0)]
        for (n, budget), g in x.groupby(["n_tasks", "budget"]):
            by_instance = g.groupby("instance_id").agg(
                unique_assignments=("assignment_bits", "nunique"),
                n_runs=("run_index", "count"),
            ).reset_index()
            diversity_rows.append({
                "algorithm": alg, "n_tasks": int(n), "budget": int(budget),
                "heldout_instances": len(by_instance),
                "mean_unique_assignments_per_instance": float(by_instance.unique_assignments.mean()),
                "median_unique_assignments_per_instance": float(by_instance.unique_assignments.median()),
                "instances_with_multiple_assignments_percent": float((by_instance.unique_assignments > 1).mean() * 100),
            })
    diversity = pd.DataFrame(diversity_rows)
    diversity.to_csv(out_dir / "tabu_assignment_diversity_heldout.csv", index=False)

    # Exact optimality results (only n=12 has exhaustive references).
    exact_rows = []
    n12 = instance_alg[(instance_alg.n_tasks == 12) & (instance_alg.replicate != 0)]
    for budget, sub in n12.groupby("budget"):
        for alg, g in sub.groupby("algorithm"):
            exact_rows.append({
                "n_tasks": 12, "budget": int(budget), "algorithm": alg, "heldout_instances": len(g),
                "mean_of_instance_median_gap_percent": float(g.median_optimality_gap_percent.mean()),
                "median_of_instance_median_gap_percent": float(g.median_optimality_gap_percent.median()),
                "mean_reference_reach_rate_percent": float(g.reference_reach_rate.mean() * 100),
            })
    exact = pd.DataFrame(exact_rows)
    exact.to_csv(out_dir / "n12_exact_optimality_heldout.csv", index=False)

    # Resource-use summaries for the two Tabu variants and all portfolio methods.
    resource = instance_alg[instance_alg.replicate != 0].groupby(["n_tasks", "budget", "algorithm"], as_index=False).agg(
        median_of_instance_median_runtime_seconds=("median_runtime_seconds", "median"),
        mean_of_instance_mean_runtime_seconds=("mean_runtime_seconds", "mean"),
        median_of_instance_median_evaluations=("median_evaluations_used", "median"),
        mean_candidate_feasibility_rate=("mean_candidate_feasibility_rate", "mean"),
        mean_unique_assignments=("unique_assignments", "mean"),
    )
    resource.to_csv(out_dir / "resource_use_heldout.csv", index=False)

    # A compact summary for every task-size/budget stratum and algorithm.
    rank_summary.to_csv(out_dir / "heldout_overall_ranks.csv", index=False)
    metadata.to_csv(out_dir / "batch_metadata.csv", index=False)
    validation.to_csv(out_dir / "archive_validation.csv", index=False)
    coverage.to_csv(out_dir / "suite_coverage.csv", index=False)
    pd.DataFrame(archive_info).to_csv(out_dir / "input_archive_hashes.csv", index=False)

    # Run-level reproducibility checks: paired stochastic seeds, all 675 instance hashes, source record counts.
    stochastic = df[df.algorithm_kind == "stochastic"]
    seed_variation = stochastic.groupby(["n_tasks", "instance_id", "budget", "run_index"]).seed.nunique()
    audit = {
        "records_total": int(len(df)),
        "records_by_source": {str(k): int(v) for k, v in df.groupby("source").size().items()},
        "records_by_size": {str(k): int(v) for k, v in df.groupby("n_tasks").size().items()},
        "all_batches_completed": bool((metadata.metadata_status == "completed").all()),
        "all_metadata_failure_counts_zero": bool((metadata.metadata_failures == 0).all()),
        "all_final_assignments_feasible": bool((df.feasible == True).all()),
        "all_objectives_finite": bool(np.isfinite(df.objective.astype(float)).all()),
        "no_evaluation_budget_overruns": bool((df.evaluations_used <= df.budget).all()),
        "no_duplicate_run_keys_within_source": bool(all(validation.duplicate_run_keys == 0)),
        "all_instance_hashes_consistent_across_sources": hash_consistent,
        "suite_manifest_sha256_consistent": suite_hash_consistent,
        "n_unique_instance_ids": int(df.instance_id.nunique()),
        "n_unique_graph_skeletons": int(df.skeleton_id.nunique()),
        "paired_stochastic_seed_groups": int(len(seed_variation)),
        "stochastic_seed_groups_with_mismatches": int((seed_variation > 1).sum()),
        "m6_1_heldout_instances_per_size": 180,
        "m6_1_heldout_skeletons_per_size": 20,
        "m6_1_excluded_replicate_index": 0,
        "m6_1_excluded_skeletons_per_size": 5,
        "m6_1_excluded_instance_variants_per_size": 45,
        "overall_heldout_skeleton_count_per_size": 20,
        "n_permutations_omnibus": permutations,
        "algorithm_order": ALGORITHM_ORDER,
        "note": "Primary M6.1 confirmatory summaries exclude replicate r00 (five calibration graph skeletons per task size and all nine paired profile variants).",
    }
    (out_dir / "audit_summary.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m5", type=Path, required=True, help="M5 raw result ZIP")
    parser.add_argument("--m6", type=Path, required=True, help="M6 additions raw result ZIP")
    parser.add_argument("--m6-1", dest="m61", type=Path, required=True, help="M6.1 diversified Tabu raw result ZIP")
    parser.add_argument("--output-dir", type=Path, default=Path("analysis"))
    parser.add_argument("--permutations", type=int, default=50000)
    args = parser.parse_args()
    sources = [("M5", args.m5), ("M6", args.m6), ("M6.1", args.m61)]
    all_records: list[dict[str, Any]] = []
    all_metadata: list[dict[str, Any]] = []
    archive_info = []
    for label, path in sources:
        if not path.is_file():
            parser.error(f"Input archive not found: {path}")
        recs, metas = read_records_from_zip(path, label)
        expected_algorithms = EXPECTED_SOURCE_ALGORITHMS[label]
        observed_algorithms = {r["algorithm"] for r in recs}
        if observed_algorithms != expected_algorithms:
            raise ValueError(f"{label} algorithms mismatch: expected {expected_algorithms}, observed {observed_algorithms}")
        archive_info.append({"source": label, "filename": path.name, "size_bytes": path.stat().st_size, "sha256": sha256_file(path)})
        print(f"Loaded {label}: {len(recs):,} records from {path.name}")
        all_records.extend(recs)
        all_metadata.extend(metas)
    df = pd.DataFrame(all_records)
    metadata = pd.DataFrame(all_metadata)
    make_outputs(df, metadata, archive_info, args.output_dir, args.permutations)
    print(f"Analysis outputs written to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
