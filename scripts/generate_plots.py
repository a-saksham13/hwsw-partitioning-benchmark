#!/usr/bin/env python3
"""Generate publication-style figures from analyze_results.py CSV outputs.

Usage:
  python scripts/generate_plots.py --analysis-dir analysis --output-dir figures

Dependencies: pandas, numpy, matplotlib.
All axes include explicit titles/labels. Matplotlib's default colour cycle is used.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ALGORITHM_LABELS = {
    "random_search": "Random search",
    "simulated_annealing": "Simulated annealing",
    "genetic_algorithm": "Genetic algorithm",
    "binary_pso": "Binary PSO",
    "greedy_improvement": "Greedy improvement",
    "tabu_search": "Tabu search",
    "fm_partitioning": "FM-style",
    "iterated_hill_climbing": "Iterated hill climbing",
    "tabu_search_diversified": "Diversified tabu",
}
ALGORITHM_ORDER = list(ALGORITHM_LABELS)


def load(analysis: Path, name: str) -> pd.DataFrame:
    path = analysis / name
    if not path.exists():
        raise FileNotFoundError(f"Missing analysis table: {path}. Run analyze_results.py first.")
    return pd.read_csv(path)


def save(fig: plt.Figure, out: Path, name: str, dpi: int) -> None:
    fig.tight_layout()
    fig.savefig(out / name, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def plot_rank_comparisons(analysis: Path, out: Path, dpi: int) -> None:
    ranks = load(analysis, "heldout_overall_ranks.csv")
    for n in [12, 40, 100]:
        sub = ranks[ranks.n_tasks == n]
        budgets = sorted(sub.budget.unique())
        fig, ax = plt.subplots(figsize=(12.5, 6.4))
        x = np.arange(len(ALGORITHM_ORDER))
        width = 0.36
        for j, budget in enumerate(budgets):
            vals = [float(sub[(sub.budget == budget) & (sub.algorithm == alg)].mean_cluster_rank.iloc[0]) for alg in ALGORITHM_ORDER]
            ax.bar(x + (j - (len(budgets)-1)/2)*width, vals, width, label=f"{budget:,} evaluations")
        ax.set_xticks(x)
        ax.set_xticklabels([ALGORITHM_LABELS[a] for a in ALGORITHM_ORDER], rotation=20, ha="right")
        ax.set_ylabel("Mean rank across independent graph skeletons (lower is better)")
        ax.set_xlabel("Algorithm")
        ax.set_title(f"Track A algorithm comparison on held-out {n}-task instances")
        ax.grid(axis="y", alpha=0.25)
        ax.legend()
        save(fig, out, f"01_mean_ranks_n{n}.png", dpi)


def plot_performance_profiles(analysis: Path, out: Path, dpi: int) -> None:
    perf = load(analysis, "heldout_instance_performance.csv")
    taus = np.array([1.0, 1.01, 1.05, 1.10, 1.25, 1.5, 2.0, 4.0, 8.0])
    for n in [12, 40, 100]:
        sub = perf[perf.n_tasks == n]
        budgets = sorted(sub.budget.unique())
        fig, axes = plt.subplots(1, len(budgets), figsize=(7.2*len(budgets), 5.4), squeeze=False)
        for ax, budget in zip(axes[0], budgets):
            part = sub[sub.budget == budget]
            for alg in ALGORITHM_ORDER:
                ratios = part.loc[part.algorithm == alg, "relative_ratio_to_best"].dropna().to_numpy()
                y = [float(np.mean(ratios <= tau)) for tau in taus]
                ax.plot(taus, y, marker="o", markersize=3, label=ALGORITHM_LABELS[alg])
            ax.set_xscale("log")
            ax.set_xlabel("Ratio to best median objective on each instance (tau)")
            ax.set_ylabel("Fraction of held-out instances with ratio <= tau")
            ax.set_title(f"{n} tasks, budget {budget:,}")
            ax.set_ylim(-0.02, 1.02)
            ax.grid(True, alpha=0.25)
        axes[0][-1].legend(loc="lower right", fontsize=8)
        save(fig, out, f"02_performance_profiles_n{n}.png", dpi)


def plot_exact_gaps(analysis: Path, out: Path, dpi: int) -> None:
    exact = load(analysis, "n12_exact_optimality_heldout.csv")
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    for alg in ALGORITHM_ORDER:
        sub = exact[exact.algorithm == alg].sort_values("budget")
        if len(sub):
            ax.plot(sub.budget, sub.mean_of_instance_median_gap_percent, marker="o", label=ALGORITHM_LABELS[alg])
    ax.set_xlabel("Objective-evaluation budget")
    ax.set_ylabel("Mean of per-instance median optimality gaps (%)")
    ax.set_title("12-task benchmark: optimality gaps against proven exact references")
    ax.grid(True, alpha=0.25)
    ax.legend(ncol=2, fontsize=8)
    save(fig, out, "03_n12_exact_optimality_gaps.png", dpi)


def plot_tabu_diversity(analysis: Path, out: Path, dpi: int) -> None:
    d = load(analysis, "tabu_assignment_diversity_heldout.csv")
    fig, ax = plt.subplots(figsize=(11.5, 6.0))
    groups = [(12,120),(12,300),(40,400),(40,1000),(100,1000),(100,2500)]
    x = np.arange(len(groups)); width = 0.36
    for j, alg in enumerate(["tabu_search", "tabu_search_diversified"]):
        vals=[]
        for n,b in groups:
            row=d[(d.algorithm==alg)&(d.n_tasks==n)&(d.budget==b)]
            vals.append(float(row.mean_unique_assignments_per_instance.iloc[0]))
        ax.bar(x+(j-0.5)*width, vals, width, label=ALGORITHM_LABELS[alg])
    ax.set_xticks(x)
    ax.set_xticklabels([f"{n} tasks\n{b:,}" for n,b in groups])
    ax.set_xlabel("Task size and objective-evaluation budget")
    ax.set_ylabel("Mean distinct final assignments across 30 runs per instance")
    ax.set_title("Assignment diversity: original vs diversified Tabu Search")
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    save(fig, out, "04_tabu_assignment_diversity.png", dpi)


def plot_tabu_quality(analysis: Path, out: Path, dpi: int) -> None:
    d = load(analysis, "tabu_direct_comparison_heldout.csv")
    fig, ax = plt.subplots(figsize=(10.8, 5.8))
    for n in [12, 40, 100]:
        sub=d[d.n_tasks==n].sort_values("budget")
        ax.errorbar(
            sub.budget,
            sub.mean_skeleton_improvement_percent,
            yerr=[
                sub.mean_skeleton_improvement_percent-sub.bootstrap_95ci_low_percent,
                sub.bootstrap_95ci_high_percent-sub.mean_skeleton_improvement_percent,
            ],
            marker="o", capsize=4, label=f"{n} tasks",
        )
    ax.axhline(0, linewidth=1)
    ax.set_xlabel("Objective-evaluation budget")
    ax.set_ylabel("Mean graph-skeleton improvement (%)\npositive means diversified Tabu is better")
    ax.set_title("Paired quality comparison: diversified vs original Tabu Search")
    ax.grid(True, alpha=0.25)
    ax.legend()
    save(fig, out, "05_tabu_quality_difference.png", dpi)


def plot_runtime_quality(analysis: Path, out: Path, dpi: int) -> None:
    resources=load(analysis,"resource_use_heldout.csv")
    ranks=load(analysis,"heldout_overall_ranks.csv")
    joined=resources.merge(ranks[["n_tasks","budget","algorithm","mean_relative_ratio_to_best"]],on=["n_tasks","budget","algorithm"],how="inner")
    for n in [12,40,100]:
        sub=joined[joined.n_tasks==n]
        fig,axes=plt.subplots(1,2,figsize=(12.5,5.4),squeeze=False)
        for ax,budget in zip(axes[0],sorted(sub.budget.unique())):
            part=sub[sub.budget==budget]
            for r in part.itertuples():
                ax.scatter(r.median_of_instance_median_runtime_seconds*1000, (r.mean_relative_ratio_to_best-1)*100,
                           s=36)
                ax.annotate(ALGORITHM_LABELS[r.algorithm],
                            (r.median_of_instance_median_runtime_seconds*1000,(r.mean_relative_ratio_to_best-1)*100),
                            xytext=(4,4),textcoords="offset points",fontsize=7)
            ax.set_xlabel("Median run time across held-out instances (ms)")
            ax.set_ylabel("Mean relative objective excess over best (%)")
            ax.set_title(f"{n} tasks, budget {budget:,}")
            ax.grid(True,alpha=0.25)
        save(fig,out,f"06_runtime_quality_n{n}.png",dpi)


def plot_profiles(analysis: Path, out: Path, dpi: int) -> None:
    prof=load(analysis,"heldout_profile_ranks.csv")
    for n in [12,40,100]:
        for dim in ["communication_profile","area_profile"]:
            sub=prof[(prof.n_tasks==n)&(prof.profile_dimension==dim)]
            if sub.empty: continue
            budgets=sorted(sub.budget.unique())
            groups=sorted(sub[dim].unique())
            fig,axes=plt.subplots(1,len(budgets),figsize=(7*len(budgets),5.3),squeeze=False)
            for ax,budget in zip(axes[0],budgets):
                part=sub[sub.budget==budget]
                x=np.arange(len(groups)); width=0.8/len(ALGORITHM_ORDER)
                for j,alg in enumerate(ALGORITHM_ORDER):
                    vals=[]
                    for group in groups:
                        v=part[(part[dim]==group)&(part.algorithm==alg)]["rank"]
                        vals.append(float(v.iloc[0]) if len(v) else np.nan)
                    ax.bar(x+j*width,vals,width,label=ALGORITHM_LABELS[alg])
                ax.set_xticks(x+width*(len(ALGORITHM_ORDER)-1)/2)
                ax.set_xticklabels([str(v).replace("_"," ") for v in groups],rotation=12,ha="right")
                ax.set_xlabel(dim.replace("_"," ").title())
                ax.set_ylabel("Mean rank within profile (lower is better)")
                ax.set_title(f"{n} tasks, budget {budget:,}")
                ax.grid(axis="y",alpha=0.22)
            axes[0][-1].legend(fontsize=7,ncol=2)
            save(fig,out,f"07_{dim}_ranks_n{n}.png",dpi)



def plot_convergence(analysis: Path, out: Path, dpi: int) -> None:
    conv = load(analysis, "heldout_convergence_summary.csv")
    for n in [12, 40, 100]:
        sub = conv[conv.n_tasks == n]
        budgets = sorted(sub.budget.unique())
        fig, axes = plt.subplots(1, len(budgets), figsize=(7.2*len(budgets), 5.4), squeeze=False)
        for ax, budget in zip(axes[0], budgets):
            part = sub[sub.budget == budget]
            for alg in ALGORITHM_ORDER:
                series = part[part.algorithm == alg].sort_values("progress_percent")
                if series.empty:
                    continue
                ax.plot(series.progress_percent, series.median_gap_percent,
                        marker="o", markersize=3, label=ALGORITHM_LABELS[alg])
                ax.fill_between(series.progress_percent,
                                series.q25_gap_percent,
                                series.q75_gap_percent, alpha=0.10)
            ax.axhline(0, linewidth=0.8)
            ax.set_xlabel("Objective-evaluation budget consumed (%)")
            if n == 12:
                ax.set_ylabel("Median optimality gap to proven optimum (%)")
            else:
                ax.set_ylabel("Median signed distance to best final median objective (%)")
            ax.set_title(f"{n} tasks, budget {budget:,}")
            ax.grid(True, alpha=0.25)
        axes[0][-1].legend(fontsize=8, loc="best")
        save(fig, out, f"08_convergence_n{n}.png", dpi)

def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--analysis-dir",type=Path,default=Path("analysis"))
    p.add_argument("--output-dir",type=Path,default=Path("figures"))
    p.add_argument("--dpi",type=int,default=180)
    args=p.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    plot_rank_comparisons(args.analysis_dir,args.output_dir,args.dpi)
    plot_performance_profiles(args.analysis_dir,args.output_dir,args.dpi)
    plot_exact_gaps(args.analysis_dir,args.output_dir,args.dpi)
    plot_tabu_diversity(args.analysis_dir,args.output_dir,args.dpi)
    plot_tabu_quality(args.analysis_dir,args.output_dir,args.dpi)
    plot_runtime_quality(args.analysis_dir,args.output_dir,args.dpi)
    plot_profiles(args.analysis_dir,args.output_dir,args.dpi)
    if (args.analysis_dir / "heldout_convergence_summary.csv").exists():
        plot_convergence(args.analysis_dir,args.output_dir,args.dpi)
    files=sorted(args.output_dir.glob('*.png'))
    print(f"Generated {len(files)} figures in {args.output_dir.resolve()}")
    for f in files: print(f"{f.name}: {f.stat().st_size/1024:.1f} KB")

if __name__=="__main__": main()
