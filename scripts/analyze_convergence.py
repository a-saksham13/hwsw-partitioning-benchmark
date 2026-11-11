#!/usr/bin/env python3
"""Summarize held-out best-so-far convergence from raw experiment ZIP archives.

Requires that analyze_results.py has already generated instance_algorithm_summary.csv.
For 12-task instances, curves are optimality gap to exhaustive references.
For 40/100-task instances, curves are signed percentage distance to the best
observed final median objective among the nine algorithms (not an optimality gap).
"""
from __future__ import annotations
import argparse, json, math, zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

ALGO_ORDER=["random_search","simulated_annealing","genetic_algorithm","binary_pso","greedy_improvement","tabu_search","fm_partitioning","iterated_hill_climbing","tabu_search_diversified"]
GRID=[10,20,30,40,50,60,70,80,90,100]


def run(args):
    summary_path=args.analysis_dir/"instance_algorithm_summary.csv"
    if not summary_path.exists(): raise FileNotFoundError(f"Run analyze_results.py first; missing {summary_path}")
    med=pd.read_csv(summary_path)
    med=med[med.replicate!=0]
    best_final=med.groupby(["n_tasks","instance_id","budget"]).median_objective.min().to_dict()
    # Each run produces 10 values. Store them by instance+algorithm+budget for run-median reduction.
    values=defaultdict(list)
    sources=[("M5",args.m5),("M6",args.m6),("M6.1",args.m61)]
    for source,zpath in sources:
        if zpath.is_dir():
            members=sorted(zpath.rglob("run_results.jsonl"))
            opener=lambda member: member.open("rb")
            labeler=lambda member: str(member.relative_to(zpath))
        else:
            zf=zipfile.ZipFile(zpath)
            members=sorted(x for x in zf.namelist() if x.endswith("run_results.jsonl"))
            opener=lambda member: zf.open(member,"r")
            labeler=lambda member: str(member)
        try:
            for member in members:
                print(f"Reading {source}:{labeler(member)}",flush=True)
                with opener(member) as stream:
                    for raw in stream:
                        if not raw.strip(): continue
                        r=json.loads(raw)
                        if int(r["replicate"])==0: continue
                        conv=r.get("convergence") or []
                        if not conv: continue
                        conv=sorted(conv,key=lambda p:int(p["evaluations"]))
                        n=int(r["n_tasks"]); budget=int(r["budget"]); alg=r["algorithm"]
                        if n==12 and r.get("reference_objective") is not None:
                            denom=float(r["reference_objective"]); metric="optimality_gap_percent"
                        else:
                            denom=float(best_final[(n,str(r["instance_id"]),budget)])
                            metric="signed_distance_to_best_final_median_percent"
                        for pct in GRID:
                            threshold=max(1,math.ceil(budget*pct/100))
                            eligible=[pt for pt in conv if int(pt["evaluations"])<=threshold]
                            point=eligible[-1] if eligible else conv[0]
                            objective=float(point["best_objective"])
                            gap=(objective-denom)/max(abs(denom),1e-12)*100
                            if n==12: gap=max(0.0,gap)
                            key=(n,budget,alg,str(r["instance_id"]),str(r["graph_family"]),int(r["replicate"]),pct,metric)
                            values[key].append(gap)
        finally:
            if not zpath.is_dir(): zf.close()
    instance_rows=[]
    for (n,b,alg,iid,fam,rep,pct,metric),gaps in values.items():
        instance_rows.append({"n_tasks":n,"budget":b,"algorithm":alg,"instance_id":iid,"graph_family":fam,"replicate":rep,"progress_percent":pct,"run_median_gap_percent":float(np.median(gaps)),"n_runs":len(gaps),"metric":metric})
    inst=pd.DataFrame(instance_rows)
    inst["skeleton_id"]=inst.graph_family+"|n"+inst.n_tasks.astype(str)+"|r"+inst.replicate.map(lambda x:f"{x:02d}")
    cluster=inst.groupby(["n_tasks","budget","algorithm","skeleton_id","progress_percent","metric"],as_index=False).run_median_gap_percent.mean()
    out=cluster.groupby(["n_tasks","budget","algorithm","progress_percent","metric"],as_index=False).agg(
        median_gap_percent=("run_median_gap_percent","median"),
        q25_gap_percent=("run_median_gap_percent",lambda x:float(np.quantile(x,0.25))),
        q75_gap_percent=("run_median_gap_percent",lambda x:float(np.quantile(x,0.75))),
        n_independent_skeletons=("skeleton_id","nunique"),
    )
    out.to_csv(args.output, index=False)
    print(f"Wrote {len(out)} convergence summary rows to {args.output}")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--m5',type=Path,required=True)
    p.add_argument('--m6',type=Path,required=True)
    p.add_argument('--m6-1',dest='m61',type=Path,required=True)
    p.add_argument('--analysis-dir',type=Path,default=Path('analysis'))
    p.add_argument('--output',type=Path,default=Path('analysis/heldout_convergence_summary.csv'))
    args=p.parse_args(); args.output.parent.mkdir(parents=True,exist_ok=True); run(args)

if __name__=='__main__': main()
