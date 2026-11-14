"""Open benchmark tools for HW/SW partitioning research."""

from .algorithms import Solution, exact_enumeration, greedy_improvement
from .advanced_algorithms import (
    fm_partitioning,
    iterated_hill_climbing,
    tabu_search,
    tabu_search_diversified,
)
from .io import load_problem_json, save_problem_json
from .experiment import run_experiment
from .analysis import summarize_results
from .ilp import milp_partitioning
from .model import Edge, Evaluation, PartitioningProblem, Task
from .suite import build_core_suite, generate_benchmark_instance
from .synthetic import generate_random_dag
from .track_b import (
    CPU as TRACK_B_CPU,
    FPGA as TRACK_B_FPGA,
    TrackBEdge,
    TrackBEvaluation,
    TrackBExactResult,
    TrackBProblem,
    TrackBSchedule,
    TrackBScheduleEntry,
    TrackBTask,
    build_track_b_suite,
    evaluate_schedule as evaluate_track_b_schedule,
    exact_track_b_reference,
    generate_track_b_instance,
    serial_schedule_generation,
)
from .stochastic import (
    binary_particle_swarm_optimization,
    genetic_algorithm,
    random_search,
    simulated_annealing,
)

__all__ = [
    "Edge",
    "TRACK_B_CPU",
    "TRACK_B_FPGA",
    "TrackBEdge",
    "TrackBEvaluation",
    "TrackBExactResult",
    "TrackBProblem",
    "TrackBSchedule",
    "TrackBScheduleEntry",
    "TrackBTask",
    "Evaluation",
    "PartitioningProblem",
    "Solution",
    "Task",
    "build_core_suite",
    "build_track_b_suite",
    "binary_particle_swarm_optimization",
    "exact_enumeration",
    "exact_track_b_reference",
    "evaluate_track_b_schedule",
    "generate_benchmark_instance",
    "generate_random_dag",
    "generate_track_b_instance",
    "genetic_algorithm",
    "fm_partitioning",
    "iterated_hill_climbing",
    "greedy_improvement",
    "load_problem_json",
    "milp_partitioning",
    "random_search",
    "run_experiment",
    "serial_schedule_generation",
    "summarize_results",
    "save_problem_json",
    "simulated_annealing",
    "tabu_search",
    "tabu_search_diversified",
]
