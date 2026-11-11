"""Run all v0.3 algorithm baselines on one frozen benchmark instance."""

from __future__ import annotations

import argparse
from pathlib import Path

from hwswbench import (
    binary_particle_swarm_optimization,
    genetic_algorithm,
    greedy_improvement,
    milp_partitioning,
    random_search,
    simulated_annealing,
)
from hwswbench.io import load_problem_json


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", type=Path, help="path to a frozen instance JSON")
    parser.add_argument("--budget", type=int, default=2_000, help="objective evaluations per method")
    parser.add_argument("--seed", type=int, default=2026, help="stochastic algorithm seed")
    args = parser.parse_args()

    problem, metadata = load_problem_json(args.instance)
    algorithms = [
        (random_search, {"max_evaluations": args.budget, "seed": args.seed}),
        (simulated_annealing, {"max_evaluations": args.budget, "seed": args.seed}),
        (
            genetic_algorithm,
            {"max_evaluations": args.budget, "seed": args.seed, "population_size": 40},
        ),
        (
            binary_particle_swarm_optimization,
            {"max_evaluations": args.budget, "seed": args.seed, "swarm_size": 30},
        ),
        (greedy_improvement, {"max_evaluations": args.budget}),
    ]

    print(f"Instance: {problem.name}")
    print(f"Tasks: {problem.n_tasks}; edges: {len(problem.edges)}")
    print(f"Metadata: {metadata}")
    print(
        "\nalgorithm,objective,hardware_area,evaluations,feasible_evaluations,"
        "runtime_seconds,optimality_proven,mip_gap"
    )

    # MILP is a solver-backed reference, not an objective-evaluation-budgeted
    # metaheuristic. Its single evaluation is only final canonical validation.
    try:
        exact_result = milp_partitioning(problem)
        print(
            f"{exact_result.algorithm},{exact_result.evaluation.objective:.9f},"
            f"{exact_result.evaluation.hardware_area:.9f},{exact_result.evaluations},"
            f"{exact_result.feasible_evaluations},{exact_result.runtime_seconds:.9f},"
            f"{exact_result.optimality_proven},{exact_result.mip_gap}"
        )
    except ImportError:
        print("MILP skipped: install the optional SciPy dependency (pip install -e '.[ilp]')")

    for algorithm, kwargs in algorithms:
        result = algorithm(problem, **kwargs)
        print(
            f"{result.algorithm},{result.evaluation.objective:.9f},"
            f"{result.evaluation.hardware_area:.9f},{result.evaluations},"
            f"{result.feasible_evaluations},{result.runtime_seconds:.9f},,"
        )


if __name__ == "__main__":
    main()
