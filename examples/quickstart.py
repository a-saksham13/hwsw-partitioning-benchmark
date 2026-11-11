"""Small example: generate an instance and compare exact and greedy solutions."""

from hwswbench.algorithms import exact_enumeration, greedy_improvement
from hwswbench.synthetic import generate_random_dag
from hwswbench.io import save_problem_json

problem = generate_random_dag(
    n_tasks=10,
    edge_probability=0.20,
    area_capacity_fraction=0.45,
    communication_scale=1.0,
    seed=42,
)

save_problem_json(problem, "instances/quickstart.json", metadata={"seed": 42})

for solution in (exact_enumeration(problem), greedy_improvement(problem)):
    print(
        f"{solution.algorithm:20s} "
        f"objective={solution.evaluation.objective:8.3f} "
        f"area={solution.evaluation.hardware_area:7.3f}/"
        f"{problem.hw_area_limit:7.3f} "
        f"evaluations={solution.evaluations}"
    )
