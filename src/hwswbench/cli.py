"""Command-line demonstration for the initial benchmark model."""

from __future__ import annotations

import argparse
import json

from .algorithms import exact_enumeration, greedy_improvement
from .io import save_problem_json
from .synthetic import generate_random_dag


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a small HW/SW partitioning benchmark demo")
    parser.add_argument("--tasks", type=int, default=12, help="number of tasks (exact solver: <=24)")
    parser.add_argument("--seed", type=int, default=7, help="synthetic instance seed")
    parser.add_argument("--edge-probability", type=float, default=0.18)
    parser.add_argument("--area-fraction", type=float, default=0.45)
    parser.add_argument("--save-instance", type=str, default=None, help="optional JSON output path")
    args = parser.parse_args()

    problem = generate_random_dag(
        n_tasks=args.tasks,
        edge_probability=args.edge_probability,
        area_capacity_fraction=args.area_fraction,
        seed=args.seed,
    )

    if args.save_instance:
        save_problem_json(
            problem,
            args.save_instance,
            metadata={
                "generator": "generate_random_dag",
                "seed": args.seed,
                "n_tasks": args.tasks,
                "edge_probability": args.edge_probability,
                "area_capacity_fraction": args.area_fraction,
            },
        )

    solutions = [greedy_improvement(problem)]
    if problem.n_tasks <= 24:
        solutions.insert(0, exact_enumeration(problem))

    output = {
        "problem": {
            "name": problem.name,
            "tasks": problem.n_tasks,
            "edges": len(problem.edges),
            "hardware_area_limit": problem.hw_area_limit,
            "seed": args.seed,
        },
        "solutions": [
            {
                "algorithm": solution.algorithm,
                "assignment": list(solution.assignment),
                "objective": solution.evaluation.objective,
                "execution_cost": solution.evaluation.execution_cost,
                "communication_cost": solution.evaluation.communication_cost,
                "hardware_area": solution.evaluation.hardware_area,
                "feasible": solution.evaluation.feasible,
                "runtime_seconds": solution.runtime_seconds,
                "objective_evaluations": solution.evaluations,
            }
            for solution in solutions
        ],
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
