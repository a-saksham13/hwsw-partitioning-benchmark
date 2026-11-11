"""Additional Track A metaheuristics introduced in milestone 6.

The algorithms deliberately share the Track A canonical evaluator and count
all calls to it against ``max_evaluations``.  This keeps their objective-budget
semantics aligned with the original stochastic optimizers.
"""

from __future__ import annotations

import math
import random
import time
from typing import Sequence

from .algorithms import Solution
from .model import Evaluation, PartitioningProblem
from .stochastic import _SearchState, _random_feasible_assignment, _repair_to_feasible


_TOL = 1e-12


def _validate_budget(max_evaluations: int) -> None:
    if isinstance(max_evaluations, bool) or not isinstance(max_evaluations, int):
        raise TypeError("max_evaluations must be an integer")
    if max_evaluations < 1:
        raise ValueError("max_evaluations must be at least 1")


def _validate_positive_int(value: int, name: str, *, allow_zero: bool = False) -> None:
    minimum = 0 if allow_zero else 1
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be a {qualifier} integer")


def tabu_search(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
    seed: int = 0,
    tabu_tenure: int = 7,
    tenure_jitter: int = 2,
) -> Solution:
    """Tabu Search using feasible one-task flips.

    The search starts at the all-software assignment. Each iteration evaluates
    the complete one-flip neighbourhood, selects the best admissible feasible
    move (even when it worsens the current objective), and makes the reverse
    flip tabu for a seeded tenure. A tabu move is allowed under aspiration if
    it improves the global incumbent. If every feasible neighbour is tabu, the
    least-recently tabu feasible move is used to avoid deadlock.

    Every candidate, including infeasible candidates, consumes one evaluator
    call. If the budget ends part-way through a neighbourhood, the partial
    neighbourhood is not used to claim a completed move; the best feasible
    candidate already observed is returned.
    """
    _validate_budget(max_evaluations)
    _validate_positive_int(tabu_tenure, "tabu_tenure")
    _validate_positive_int(tenure_jitter, "tenure_jitter", allow_zero=True)

    rng = random.Random(seed)
    started_at = time.perf_counter()
    state = _SearchState(problem, "tabu_search", seed)
    current_assignment = problem.all_software_assignment()
    state.evaluate(current_assignment)
    tabu_until: dict[int, int] = {}
    iteration = 0

    while state.evaluations < max_evaluations:
        best_admissible: tuple[float, int, tuple[int, ...], Evaluation] | None = None
        best_fallback: tuple[int, float, int, tuple[int, ...], Evaluation] | None = None
        complete_neighbourhood = True
        for index in range(problem.n_tasks):
            if state.evaluations >= max_evaluations:
                complete_neighbourhood = False
                break

            candidate_list = list(current_assignment)
            candidate_list[index] = 1 - candidate_list[index]
            candidate = tuple(candidate_list)
            incumbent_before = state.best_evaluation.objective
            candidate_evaluation = state.evaluate(candidate)
            if not candidate_evaluation.feasible:
                continue

            expiry = tabu_until.get(index, -1)
            is_tabu = iteration < expiry
            aspirational = candidate_evaluation.objective < incumbent_before - _TOL
            if not is_tabu or aspirational:
                key = (candidate_evaluation.objective, index, candidate, candidate_evaluation)
                if best_admissible is None or key[:2] < best_admissible[:2]:
                    best_admissible = key

            fallback_key = (
                expiry if is_tabu else -1,
                candidate_evaluation.objective,
                index,
                candidate,
                candidate_evaluation,
            )
            if best_fallback is None or fallback_key[:3] < best_fallback[:3]:
                best_fallback = fallback_key

        if not complete_neighbourhood:
            break
        selected = best_admissible
        if selected is None and best_fallback is not None:
            selected = (
                best_fallback[1],
                best_fallback[2],
                best_fallback[3],
                best_fallback[4],
            )
        if selected is None:
            break

        _, selected_index, current_assignment, _ = selected
        tenure = max(1, tabu_tenure + rng.randint(-tenure_jitter, tenure_jitter))
        tabu_until[selected_index] = iteration + tenure + 1
        iteration += 1

    return state.solution(started_at)



def tabu_search_diversified(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
    seed: int = 0,
    tabu_tenure: int = 7,
    tenure_jitter: int = 2,
    swap_candidates: int = 12,
    move_tolerance_fraction: float = 0.0005,
) -> Solution:
    """Tabu Search with a sampled 1-for-1 exchange neighbourhood.

    This M6.1 variant preserves the proven all-software initial state and the
    one-task-flip neighbourhood of :func:`tabu_search`, while adding a bounded
    sample of exchanges between one hardware-assigned and one software-assigned
    task. Such exchanges can move between hardware subsets even when neither
    individual flip is attractive or feasible. The sample is seeded, so runs
    are reproducible but can explore different exchange moves.

    Each iteration evaluates all one-task flips and up to ``swap_candidates``
    distinct 1-for-1 exchanges. Feasible moves are ranked by the canonical
    objective; exact objective ties are broken randomly with the run seed.
    The selected move's reverse attribute (task index for a flip, task pair for
    an exchange) is tabu for a seeded tenure. A tabu move is allowed if it
    improves the global incumbent (aspiration). Among admissible moves, the
    seeded random choice is restricted to moves within a small relative
    tolerance of the best objective. If every feasible move is tabu, the
    earliest-expiring move is used with the same tolerance and seeded tie-break.

    Every candidate, including infeasible candidates, consumes one objective
    evaluation. The complete combined neighbourhood must be scanned before a
    move is accepted. If the budget ends part-way through a scan, the best
    feasible assignment observed so far is returned without accepting a partial
    scan's move. ``swap_candidates=0`` recovers a randomized-tie variant of the
    original one-flip neighbourhood.
    """
    _validate_budget(max_evaluations)
    _validate_positive_int(tabu_tenure, "tabu_tenure")
    _validate_positive_int(tenure_jitter, "tenure_jitter", allow_zero=True)
    _validate_positive_int(swap_candidates, "swap_candidates", allow_zero=True)
    if (
        isinstance(move_tolerance_fraction, bool)
        or not isinstance(move_tolerance_fraction, (int, float))
        or not math.isfinite(float(move_tolerance_fraction))
        or not 0.0 <= float(move_tolerance_fraction) <= 0.01
    ):
        raise ValueError("move_tolerance_fraction must be finite and between 0 and 0.01")

    rng = random.Random(seed)
    started_at = time.perf_counter()
    state = _SearchState(problem, "tabu_search_diversified", seed)
    current_assignment = problem.all_software_assignment()
    current_evaluation = state.evaluate(current_assignment)
    tabu_until: dict[tuple[int, ...], int] = {}
    iteration = 0

    while state.evaluations < max_evaluations:
        feasible_moves: list[
            tuple[float, tuple[int, ...], tuple[int, ...], Evaluation, int, bool]
        ] = []
        complete_neighbourhood = True

        def evaluate_move(
            candidate: tuple[int, ...], move_key: tuple[int, ...]
        ) -> None:
            nonlocal complete_neighbourhood
            if state.evaluations >= max_evaluations:
                complete_neighbourhood = False
                return
            incumbent_before = state.best_evaluation.objective
            candidate_evaluation = state.evaluate(candidate)
            if not candidate_evaluation.feasible:
                return
            expiry = tabu_until.get(move_key, -1)
            is_tabu = iteration < expiry
            aspirational = candidate_evaluation.objective < incumbent_before - _TOL
            feasible_moves.append(
                (
                    candidate_evaluation.objective,
                    move_key,
                    candidate,
                    candidate_evaluation,
                    expiry,
                    is_tabu and not aspirational,
                )
            )

        # Complete one-bit neighbourhood.
        for index in range(problem.n_tasks):
            if state.evaluations >= max_evaluations:
                complete_neighbourhood = False
                break
            candidate_list = list(current_assignment)
            candidate_list[index] = 1 - candidate_list[index]
            evaluate_move(tuple(candidate_list), (0, index))

        # Evaluate a bounded, seeded sample of exchanges only when the
        # admissible one-flip neighbourhood has no improving move. This keeps
        # the original descent trajectory when it is productive, while giving
        # the search a way out of one-flip local optima and area traps.
        admissible_flips = [move for move in feasible_moves if not move[5]]
        best_flip_objective = min(
            (move[0] for move in admissible_flips), default=float("inf")
        )
        should_probe_exchanges = (
            complete_neighbourhood
            and swap_candidates > 0
            and best_flip_objective >= current_evaluation.objective - _TOL
        )
        if should_probe_exchanges:
            hardware_indices = [i for i, bit in enumerate(current_assignment) if bit]
            software_indices = [i for i, bit in enumerate(current_assignment) if not bit]
            possible_pairs = [
                (hardware_index, software_index)
                for hardware_index in hardware_indices
                for software_index in software_indices
            ]
            n_sample = min(swap_candidates, len(possible_pairs))
            sampled_pairs = rng.sample(possible_pairs, n_sample) if n_sample else []
            for hardware_index, software_index in sampled_pairs:
                if state.evaluations >= max_evaluations:
                    complete_neighbourhood = False
                    break
                candidate_list = list(current_assignment)
                candidate_list[hardware_index] = 0
                candidate_list[software_index] = 1
                move_key = (1, min(hardware_index, software_index), max(hardware_index, software_index))
                evaluate_move(tuple(candidate_list), move_key)

        if not complete_neighbourhood:
            break

        admissible = [move for move in feasible_moves if not move[5]]
        if admissible:
            best_objective = min(move[0] for move in admissible)
            move_tolerance = float(move_tolerance_fraction) * max(abs(best_objective), 1.0)
            best_moves = [
                move for move in admissible
                if move[0] <= best_objective + move_tolerance + _TOL
            ]
            selected = rng.choice(best_moves)
        elif feasible_moves:
            earliest_expiry = min(move[4] for move in feasible_moves)
            fallback = [move for move in feasible_moves if move[4] == earliest_expiry]
            best_fallback_objective = min(move[0] for move in fallback)
            move_tolerance = float(move_tolerance_fraction) * max(abs(best_fallback_objective), 1.0)
            best_fallback = [
                move for move in fallback
                if move[0] <= best_fallback_objective + move_tolerance + _TOL
            ]
            selected = rng.choice(best_fallback)
        else:
            break

        _, move_key, current_assignment, current_evaluation, _, _ = selected
        tenure = max(1, tabu_tenure + rng.randint(-tenure_jitter, tenure_jitter))
        tabu_until[move_key] = iteration + tenure + 1
        iteration += 1

    return state.solution(started_at)


def fm_partitioning(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
) -> Solution:
    """Feasibility-preserving FM-style single-vertex partition refinement.

    This adapts the gain-based pass idea of Fiduccia--Mattheyses to Track A's
    binary, area-constrained assignment problem. At each step, every unlocked
    task's one-bit flip is scored with the canonical evaluator; the feasible
    move with the lowest objective is selected and that task is locked for the
    remainder of the pass. Moves may temporarily worsen the objective. The
    best prefix of a completed pass is retained, and further passes start from
    that prefix. A pass interrupted by the evaluation cap cannot establish a
    local optimum; the best feasible assignment observed so far is returned.

    Unlike textbook Kernighan--Lin bisection, this does not enforce equal-sized
    blocks or exchange vertex pairs. The hardware-area knapsack constraint is
    maintained at every accepted move, so the method is explicitly described
    as an FM-style adaptation rather than a direct reproduction.
    """
    _validate_budget(max_evaluations)
    started_at = time.perf_counter()
    state = _SearchState(problem, "fm_partitioning", seed=None)
    current_assignment = problem.all_software_assignment()
    current_evaluation = state.evaluate(current_assignment)

    while state.evaluations < max_evaluations:
        locked: set[int] = set()
        best_prefix_assignment = current_assignment
        best_prefix_evaluation = current_evaluation
        best_prefix_depth = 0
        pass_complete = True

        while len(locked) < problem.n_tasks:
            best_move: tuple[float, int, tuple[int, ...], Evaluation] | None = None
            for index in range(problem.n_tasks):
                if index in locked:
                    continue
                if state.evaluations >= max_evaluations:
                    pass_complete = False
                    break

                candidate_list = list(current_assignment)
                candidate_list[index] = 1 - candidate_list[index]
                candidate = tuple(candidate_list)
                candidate_evaluation = state.evaluate(candidate)
                if not candidate_evaluation.feasible:
                    continue
                key = (candidate_evaluation.objective, index, candidate, candidate_evaluation)
                if best_move is None or key[:2] < best_move[:2]:
                    best_move = key

            if not pass_complete:
                break
            if best_move is None:
                break

            _, selected_index, current_assignment, current_evaluation = best_move
            locked.add(selected_index)
            if current_evaluation.objective < best_prefix_evaluation.objective - _TOL:
                best_prefix_assignment = current_assignment
                best_prefix_evaluation = current_evaluation
                best_prefix_depth = len(locked)

        if not pass_complete or best_prefix_depth == 0:
            break
        current_assignment = best_prefix_assignment
        current_evaluation = best_prefix_evaluation

    return state.solution(started_at)


def _perturb_feasible_assignment(
    problem: PartitioningProblem,
    assignment: Sequence[int],
    rng: random.Random,
    perturbation_size: int,
) -> tuple[int, ...] | None:
    """Perturb an assignment while preserving the hardware-area constraint."""
    n_tasks = problem.n_tasks
    attempts = min(12, max(4, n_tasks))
    for _ in range(attempts):
        indices = list(range(n_tasks))
        rng.shuffle(indices)
        candidate = list(assignment)
        for index in indices[:perturbation_size]:
            candidate[index] = 1 - candidate[index]
        repaired = _repair_to_feasible(problem, candidate, rng)
        if repaired != tuple(assignment):
            return repaired

    random_candidate = _random_feasible_assignment(problem, rng)
    if random_candidate != tuple(assignment):
        return random_candidate

    # There is always a feasible one-flip neighbour unless the current
    # assignment is all-software and no individual task fits the area limit.
    current_area = sum(
        task.hw_area for task, bit in zip(problem.tasks, assignment) if bit
    )
    for index, bit in enumerate(assignment):
        if bit == 1 or current_area + problem.tasks[index].hw_area <= problem.hw_area_limit + 1e-9:
            candidate = list(assignment)
            candidate[index] = 1 - candidate[index]
            return tuple(candidate)
    return None


def iterated_hill_climbing(
    problem: PartitioningProblem,
    max_evaluations: int = 1_000,
    seed: int = 0,
    perturbation_size: int | None = None,
) -> Solution:
    """Iterated best-improvement hill climbing with feasible perturbations.

    Each descent phase scans the complete one-flip neighbourhood and takes the
    best strictly improving move. At a one-flip local optimum, the current
    global incumbent is perturbed and another descent phase begins. The default
    perturbation flips approximately ``sqrt(n_tasks)`` bits before repairing
    hardware area feasibility. All candidate scoring uses the canonical
    evaluator and consumes the common evaluation budget.
    """
    _validate_budget(max_evaluations)
    if perturbation_size is None:
        perturbation_size = min(problem.n_tasks, max(2, math.ceil(math.sqrt(problem.n_tasks))))
    _validate_positive_int(perturbation_size, "perturbation_size")
    if perturbation_size > problem.n_tasks:
        raise ValueError("perturbation_size cannot exceed the number of tasks")

    rng = random.Random(seed)
    started_at = time.perf_counter()
    state = _SearchState(problem, "iterated_hill_climbing", seed)
    current_assignment = problem.all_software_assignment()
    current_evaluation = state.evaluate(current_assignment)

    while state.evaluations < max_evaluations:
        # Steepest-descent phase. Never claim a local optimum after a partial scan.
        descent_complete = True
        while True:
            best_neighbour: tuple[float, int, tuple[int, ...], Evaluation] | None = None
            for index in range(problem.n_tasks):
                if state.evaluations >= max_evaluations:
                    descent_complete = False
                    break
                candidate_list = list(current_assignment)
                candidate_list[index] = 1 - candidate_list[index]
                candidate = tuple(candidate_list)
                candidate_evaluation = state.evaluate(candidate)
                if not candidate_evaluation.feasible:
                    continue
                if candidate_evaluation.objective >= current_evaluation.objective - _TOL:
                    continue
                key = (candidate_evaluation.objective, index, candidate, candidate_evaluation)
                if best_neighbour is None or key[:2] < best_neighbour[:2]:
                    best_neighbour = key

            if not descent_complete:
                break
            if best_neighbour is None:
                break
            _, _, current_assignment, current_evaluation = best_neighbour

        if not descent_complete or state.evaluations >= max_evaluations:
            break

        # Start the next iteration from the best incumbent, not a worse basin.
        assert state.best_assignment is not None and state.best_evaluation is not None
        current_assignment = state.best_assignment
        current_evaluation = state.best_evaluation
        perturbed = _perturb_feasible_assignment(
            problem, current_assignment, rng, perturbation_size
        )
        if perturbed is None or perturbed == current_assignment:
            break
        current_assignment = perturbed
        current_evaluation = state.evaluate(current_assignment)

    return state.solution(started_at)
