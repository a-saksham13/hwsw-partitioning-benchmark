"""M9 scheduling heuristics and metaheuristics for Track B.

All methods produce schedules through the shared Track B schedule builder / SSGS
and are scored by the canonical makespan evaluator. GA and Tabu Search count
one evaluation for every decoded candidate schedule.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
import math
import random
from typing import Any

from .evaluate import evaluate_schedule
from .model import CPU, FPGA, TrackBProblem, TrackBSchedule
from .sgs import ScheduleBuilder, serial_schedule_generation


@dataclass(frozen=True, slots=True)
class TrackBAlgorithmResult:
    algorithm: str
    schedule: TrackBSchedule
    makespan: float
    evaluations: int
    runtime_seconds: float
    seed: int | None
    details: dict[str, Any]


@dataclass(frozen=True, slots=True)
class _Candidate:
    modes: tuple[int, ...]  # 0 = CPU, 1 = FPGA, in problem.task_ids order
    keys: tuple[float, ...]  # random-key priorities in the same task order
    schedule: TrackBSchedule
    makespan: float


def _descendant_counts(problem: TrackBProblem) -> dict[str, int]:
    successors = problem.successors
    cache: dict[str, set[str]] = {}

    def visit(task_id: str) -> set[str]:
        if task_id not in cache:
            found: set[str] = set()
            for edge in successors[task_id]:
                found.add(edge.dst)
                found.update(visit(edge.dst))
            cache[task_id] = found
        return cache[task_id]

    return {task_id: len(visit(task_id)) for task_id in problem.task_ids}


def _upward_ranks(problem: TrackBProblem, *, heft: bool) -> dict[str, float]:
    successors = problem.successors
    tasks = problem.task_by_id
    ranks: dict[str, float] = {}

    def rank(task_id: str) -> float:
        if task_id in ranks:
            return ranks[task_id]
        task = tasks[task_id]
        compute = (
            (task.cpu_time + task.fpga_time) / 2.0
            if heft
            else min(task.cpu_time, task.fpga_time)
        )
        continuation = max(
            (
                edge.transfer_time * 0.5 + rank(edge.dst)
                for edge in successors[task_id]
            ),
            default=0.0,
        )
        ranks[task_id] = compute + continuation
        return ranks[task_id]

    for task_id in problem.task_ids:
        rank(task_id)
    return ranks


def _constructive_schedule(
    problem: TrackBProblem,
    *,
    method: str,
) -> tuple[TrackBSchedule, int, dict[str, Any], float]:
    """Build one schedule with a dynamic ready-list and shared resource model."""
    if method not in ("list_scheduling", "heft"):
        raise ValueError("method must be 'list_scheduling' or 'heft'")
    builder = ScheduleBuilder(problem)
    ranks = _upward_ranks(problem, heft=(method == "heft"))
    descendants = _descendant_counts(problem)
    task_map = problem.task_by_id
    selection_trace: list[dict[str, Any]] = []

    while len(builder.placed) < problem.n_tasks:
        ready = list(builder.ready_tasks)
        if not ready:
            raise RuntimeError("no ready task found while constructing a schedule")
        if method == "heft":
            selected = min(ready, key=lambda task_id: (-ranks[task_id], task_id))
            candidates = []
            for mode in (CPU, FPGA):
                start = builder.earliest_start(selected, mode)
                finish = start + task_map[selected].duration(mode)
                candidates.append((finish, start, 0 if mode == CPU else 1, mode))
            _, _, _, selected_mode = min(candidates)
            mode_scores = {item[3]: item[0] for item in candidates}
        else:
            selected = min(
                ready,
                key=lambda task_id: (-ranks[task_id], -descendants[task_id], task_id),
            )
            task = task_map[selected]
            # Plain list scheduling maps to the locally faster implementation;
            # resource contention is resolved by the shared SSGS.
            selected_mode = FPGA if task.fpga_time < task.cpu_time else CPU
            mode_scores = {
                CPU: task.cpu_time,
                FPGA: task.fpga_time,
            }
        entry = builder.place(selected, selected_mode)
        selection_trace.append(
            {
                "task_id": selected,
                "mode": selected_mode,
                "start": entry.start,
                "priority": ranks[selected],
                "mode_scores": mode_scores,
            }
        )

    schedule = builder.build()
    evaluation = evaluate_schedule(problem, schedule)
    if not evaluation.feasible or evaluation.makespan is None:
        raise RuntimeError("constructive Track B algorithm produced infeasible schedule")
    return schedule, 1, {"selection_trace": selection_trace, "priority_metric": "upward_rank"}, evaluation.makespan


def list_scheduling(problem: TrackBProblem) -> TrackBAlgorithmResult:
    started = perf_counter()
    schedule, evaluations, details, makespan = _constructive_schedule(problem, method="list_scheduling")
    return TrackBAlgorithmResult(
        algorithm="list_scheduling",
        schedule=schedule,
        makespan=makespan,
        evaluations=evaluations,
        runtime_seconds=perf_counter() - started,
        seed=None,
        details=details,
    )


def heft_scheduling(problem: TrackBProblem) -> TrackBAlgorithmResult:
    started = perf_counter()
    schedule, evaluations, details, makespan = _constructive_schedule(problem, method="heft")
    details["priority_metric"] = "average_compute_plus_expected_transfer_upward_rank"
    details["mapping_rule"] = "earliest_finish_time_over_cpu_and_fpga"
    return TrackBAlgorithmResult(
        algorithm="heft",
        schedule=schedule,
        makespan=makespan,
        evaluations=evaluations,
        runtime_seconds=perf_counter() - started,
        seed=None,
        details=details,
    )


def _topological_order_from_keys(problem: TrackBProblem, keys: tuple[float, ...]) -> tuple[str, ...]:
    priority = dict(zip(problem.task_ids, keys))
    predecessors = problem.predecessors
    successors = problem.successors
    ready = [task_id for task_id in problem.task_ids if not predecessors[task_id]]
    order: list[str] = []
    while ready:
        task_id = min(ready, key=lambda item: (priority[item], item))
        ready.remove(task_id)
        order.append(task_id)
        for edge in successors[task_id]:
            if edge.dst not in order and edge.dst not in ready:
                if all(parent.src in order for parent in predecessors[edge.dst]):
                    ready.append(edge.dst)
    if len(order) != problem.n_tasks:
        raise RuntimeError("random-key priority decoder failed to produce a topological order")
    return tuple(order)


def _evaluate_candidate(
    problem: TrackBProblem,
    modes: tuple[int, ...],
    keys: tuple[float, ...],
) -> _Candidate:
    assignment = {
        task_id: (FPGA if bit else CPU)
        for task_id, bit in zip(problem.task_ids, modes)
    }
    order = _topological_order_from_keys(problem, keys)
    schedule = serial_schedule_generation(problem, assignment, order)
    evaluation = evaluate_schedule(problem, schedule)
    if not evaluation.feasible or evaluation.makespan is None:
        raise RuntimeError("Track B chromosome decoded to an infeasible schedule")
    return _Candidate(modes=modes, keys=keys, schedule=schedule, makespan=evaluation.makespan)


def _keys_from_order(problem: TrackBProblem, order: tuple[str, ...]) -> tuple[float, ...]:
    ranks = {task_id: float(idx) for idx, task_id in enumerate(order)}
    return tuple(ranks[task_id] for task_id in problem.task_ids)


def genetic_algorithm(
    problem: TrackBProblem,
    *,
    seed: int,
    evaluation_budget: int = 500,
    population_size: int = 30,
    mutation_rate: float = 0.12,
    elite_count: int = 2,
) -> TrackBAlgorithmResult:
    """GA over CPU/FPGA modes and random-key topological priorities."""
    if evaluation_budget < 1:
        raise ValueError("evaluation_budget must be at least 1")
    if population_size < 2:
        raise ValueError("population_size must be at least 2")
    if not 0 <= mutation_rate <= 1:
        raise ValueError("mutation_rate must be between 0 and 1")
    if elite_count < 1 or elite_count >= population_size:
        raise ValueError("elite_count must be in [1, population_size)")

    started = perf_counter()
    rng = random.Random(seed)
    n = problem.n_tasks
    pop_size = min(population_size, evaluation_budget)
    population: list[_Candidate] = []
    evaluations = 0

    # Seed the population with HEFT's mode/order phenotype, then diversify.
    heft_schedule, _, _, heft_makespan = _constructive_schedule(problem, method="heft")
    heft_modes_by_id = {entry.task_id: int(entry.mode == FPGA) for entry in heft_schedule.entries}
    heft_order = tuple(entry.task_id for entry in heft_schedule.entries)
    seeded_modes = tuple(heft_modes_by_id[task_id] for task_id in problem.task_ids)
    seeded_keys = _keys_from_order(problem, heft_order)
    first = _Candidate(
        modes=seeded_modes, keys=seeded_keys, schedule=heft_schedule, makespan=heft_makespan
    )
    population.append(first)
    evaluations += 1

    while len(population) < pop_size:
        modes = tuple(rng.randrange(2) for _ in range(n))
        keys = tuple(rng.random() for _ in range(n))
        population.append(_evaluate_candidate(problem, modes, keys))
        evaluations += 1

    generations = 0

    def tournament() -> _Candidate:
        contenders = rng.sample(population, k=min(3, len(population)))
        return min(contenders, key=lambda item: item.makespan)

    while evaluations < evaluation_budget:
        population.sort(key=lambda item: item.makespan)
        next_population = population[: min(elite_count, len(population))]
        while len(next_population) < pop_size and evaluations < evaluation_budget:
            parent_a, parent_b = tournament(), tournament()
            child_modes: list[int] = []
            child_keys: list[float] = []
            for idx in range(n):
                if rng.random() < 0.5:
                    child_modes.append(parent_a.modes[idx])
                    child_keys.append(parent_a.keys[idx])
                else:
                    child_modes.append(parent_b.modes[idx])
                    child_keys.append(parent_b.keys[idx])
                if rng.random() < mutation_rate:
                    child_modes[-1] = 1 - child_modes[-1]
                if rng.random() < mutation_rate:
                    child_keys[-1] += rng.gauss(0.0, 0.35)
            candidate = _evaluate_candidate(
                problem, tuple(child_modes), tuple(child_keys)
            )
            evaluations += 1
            next_population.append(candidate)
        population = next_population
        generations += 1

    best = min(population, key=lambda item: item.makespan)
    return TrackBAlgorithmResult(
        algorithm="genetic_algorithm",
        schedule=best.schedule,
        makespan=best.makespan,
        evaluations=evaluations,
        runtime_seconds=perf_counter() - started,
        seed=seed,
        details={
            "population_size": pop_size,
            "generations": generations,
            "mutation_rate": mutation_rate,
            "elite_count": elite_count,
            "chromosome": "binary_mode_assignment_plus_random_keys",
            "decoder": "shared_serial_schedule_generation_scheme",
        },
    )


def tabu_search(
    problem: TrackBProblem,
    *,
    seed: int,
    evaluation_budget: int = 500,
    swap_neighbors: int | None = None,
    tenure_min: int = 5,
    tenure_max: int = 12,
) -> TrackBAlgorithmResult:
    """Tabu search over mode flips and priority-key swaps."""
    if evaluation_budget < 1:
        raise ValueError("evaluation_budget must be at least 1")
    if tenure_min < 1 or tenure_max < tenure_min:
        raise ValueError("tabu tenure bounds must satisfy 1 <= min <= max")

    started = perf_counter()
    rng = random.Random(seed)
    n = problem.n_tasks
    heft_schedule, _, _, heft_makespan = _constructive_schedule(problem, method="heft")
    modes_by_id = {entry.task_id: int(entry.mode == FPGA) for entry in heft_schedule.entries}
    order = tuple(entry.task_id for entry in heft_schedule.entries)
    current_modes = tuple(modes_by_id[task_id] for task_id in problem.task_ids)
    current_keys = _keys_from_order(problem, order)
    # HEFT supplies a common feasible starting point. Seeded action ordering,
    # swap sampling and tabu-tenure jitter diversify the subsequent search.
    current = _Candidate(
        modes=current_modes, keys=current_keys, schedule=heft_schedule, makespan=heft_makespan
    )
    evaluations = 1
    best = current
    tabu_until: dict[tuple[Any, ...], int] = {}
    iteration = 0
    neighborhood_swaps = swap_neighbors if swap_neighbors is not None else min(max(6, n), n * (n - 1) // 2)
    neighborhood_swaps = max(0, min(neighborhood_swaps, n * (n - 1) // 2))

    while evaluations < evaluation_budget:
        iteration += 1
        actions: list[tuple[Any, ...]] = [("mode", idx) for idx in range(n)]
        all_pairs = [(a, b) for a in range(n) for b in range(a + 1, n)]
        if neighborhood_swaps:
            actions.extend(("swap", a, b) for a, b in rng.sample(all_pairs, k=neighborhood_swaps))
        rng.shuffle(actions)
        candidates: list[tuple[_Candidate, tuple[Any, ...], tuple[Any, ...]]] = []
        for action in actions:
            if evaluations >= evaluation_budget:
                break
            modes = list(current.modes)
            keys = list(current.keys)
            if action[0] == "mode":
                idx = int(action[1])
                old_mode = modes[idx]
                modes[idx] = 1 - modes[idx]
                move_key = ("mode", idx, modes[idx])
                reverse_key = ("mode", idx, old_mode)
            else:
                a, b = int(action[1]), int(action[2])
                keys[a], keys[b] = keys[b], keys[a]
                move_key = ("swap", min(a, b), max(a, b))
                reverse_key = move_key
            candidate = _evaluate_candidate(problem, tuple(modes), tuple(keys))
            evaluations += 1
            is_tabu = tabu_until.get(move_key, -1) > iteration
            aspiration = candidate.makespan < best.makespan - 1e-9
            if not is_tabu or aspiration:
                candidates.append((candidate, reverse_key, move_key))

        if not candidates:
            tabu_until.clear()
            continue
        candidates.sort(key=lambda item: item[0].makespan)
        top_value = candidates[0][0].makespan
        tied = [item for item in candidates if math.isclose(item[0].makespan, top_value, rel_tol=1e-12, abs_tol=1e-9)]
        chosen, reverse_key, _ = rng.choice(tied)
        current = chosen
        tabu_until[reverse_key] = iteration + rng.randint(tenure_min, tenure_max)
        if current.makespan < best.makespan - 1e-9:
            best = current

    return TrackBAlgorithmResult(
        algorithm="tabu_search",
        schedule=best.schedule,
        makespan=best.makespan,
        evaluations=evaluations,
        runtime_seconds=perf_counter() - started,
        seed=seed,
        details={
            "iterations": iteration,
            "swap_neighbors_per_iteration": neighborhood_swaps,
            "tabu_tenure": [tenure_min, tenure_max],
            "neighborhood": "single_mode_flips_and_priority_key_swaps",
            "initialization": "HEFT_solution_with_seeded_neighborhood_ordering",
            "decoder": "shared_serial_schedule_generation_scheme",
        },
    )
