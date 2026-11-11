"""Reproducible experiment runner for the frozen Track A benchmark suite.

The runner supports two separate experiment modes: fixed objective-evaluation
budgets (the historical default) and cooperative process-CPU-time limits. Both
write run-level records, while CPU-time runs additionally capture evaluation
throughput and time-to-target diagnostics.
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import time
from typing import Any, Callable, Mapping, Sequence

from .algorithms import Solution, greedy_improvement
from .advanced_algorithms import (
    fm_partitioning,
    iterated_hill_climbing,
    tabu_search,
    tabu_search_diversified,
)
from .io import load_problem_json
from .stochastic import (
    binary_particle_swarm_optimization,
    genetic_algorithm,
    random_search,
    simulated_annealing,
)


ALGORITHM_FUNCTIONS: dict[str, Callable[..., Solution]] = {
    "random_search": random_search,
    "simulated_annealing": simulated_annealing,
    "genetic_algorithm": genetic_algorithm,
    "binary_pso": binary_particle_swarm_optimization,
    "greedy_improvement": greedy_improvement,
    "tabu_search": tabu_search,
    "tabu_search_diversified": tabu_search_diversified,
    "fm_partitioning": fm_partitioning,
    "iterated_hill_climbing": iterated_hill_climbing,
}
DETERMINISTIC_ALGORITHMS = {"greedy_improvement", "fm_partitioning"}
DEFAULT_ALGORITHMS = tuple(ALGORITHM_FUNCTIONS)
DEFAULT_ALGORITHM_PARAMS: dict[str, dict[str, Any]] = {
    "random_search": {},
    "simulated_annealing": {
        "initial_temperature": 10.0,
        "cooling_rate": 0.995,
        "minimum_temperature": 1e-8,
    },
    "genetic_algorithm": {
        "population_size": 40,
        "crossover_probability": 0.9,
        "mutation_probability": None,
        "tournament_size": 3,
        "elitism": 1,
    },
    "binary_pso": {
        "swarm_size": 30,
        "inertia": 0.7,
        "cognitive": 1.5,
        "social": 1.5,
        "velocity_limit": 4.0,
    },
    "greedy_improvement": {},
    "tabu_search": {"tabu_tenure": 7, "tenure_jitter": 2},
    "tabu_search_diversified": {
        "tabu_tenure": 7,
        "tenure_jitter": 2,
        "swap_candidates": 12,
        "move_tolerance_fraction": 0.0005,
    },
    "fm_partitioning": {},
    "iterated_hill_climbing": {"perturbation_size": None},
}
FORBIDDEN_PARAMETER_OVERRIDES = {"max_evaluations", "seed"}
RUN_SCHEMA_VERSION = 2
TIME_RUN_SCHEMA_VERSION = 3


class ExperimentError(RuntimeError):
    """Raised when an experiment configuration or suite is invalid."""


class _TimeBudgetReached(Exception):
    """Internal cooperative stop signal for time-limited searches."""


class _TimeBudgetedProblem:
    """Problem proxy enforcing a cooperative CPU-time or wall-time deadline.

    CPU mode uses ``process_time_ns``. Wall mode uses ``perf_counter_ns``, a
    high-resolution monotonic performance clock that includes elapsed waiting
    time. Both modes check deadlines before objective evaluations; an
    in-progress operation is allowed to finish and its overshoot is recorded.
    """

    def __init__(
        self,
        problem: Any,
        time_budget_seconds: float,
        reference_objective: float | None,
        *,
        budget_clock: str,
    ):
        if budget_clock not in {"cpu_time", "wall_time"}:
            raise ValueError("budget_clock must be 'cpu_time' or 'wall_time'")
        self._problem = problem
        self.time_budget_seconds = float(time_budget_seconds)
        self.budget_clock = budget_clock
        self.started_cpu_ns = time.process_time_ns()
        self.started_wall_ns = time.perf_counter_ns()
        self.reference_objective = reference_objective
        self.evaluations = 0
        self.feasible_evaluations = 0
        self.best_assignment: tuple[int, ...] | None = None
        self.best_evaluation: Any | None = None
        self.best_history: list[float] = []
        self.improvement_events: list[dict[str, float | int]] = []
        self.target_times: dict[str, float | None] = {
            "time_to_1pct_cpu_seconds": None,
            "time_to_0_5pct_cpu_seconds": None,
            "time_to_0_1pct_cpu_seconds": None,
            "time_to_optimum_cpu_seconds": None,
            "time_to_1pct_wall_seconds": None,
            "time_to_0_5pct_wall_seconds": None,
            "time_to_0_1pct_wall_seconds": None,
            "time_to_optimum_wall_seconds": None,
        }
        self.deadline_triggered = False
        self.initialization_fallback_used = False

    def __getattr__(self, name: str) -> Any:
        return getattr(self._problem, name)

    @property
    def cpu_elapsed(self) -> float:
        return max(0, time.process_time_ns() - self.started_cpu_ns) / 1_000_000_000

    @property
    def wall_elapsed(self) -> float:
        return max(0, time.perf_counter_ns() - self.started_wall_ns) / 1_000_000_000

    @property
    def budget_elapsed(self) -> float:
        return self.cpu_elapsed if self.budget_clock == "cpu_time" else self.wall_elapsed

    def _capture_target_times(self, objective: float) -> None:
        if self.reference_objective is None:
            return
        reference = self.reference_objective
        denominator = max(abs(reference), 1e-12)
        gap_percent = max(0.0, objective - reference) / denominator * 100.0
        cpu_elapsed = self.cpu_elapsed
        wall_elapsed = self.wall_elapsed
        target_keys = {
            1.0: "1pct",
            0.5: "0_5pct",
            0.1: "0_1pct",
        }
        for threshold, suffix in target_keys.items():
            cpu_key = f"time_to_{suffix}_cpu_seconds"
            wall_key = f"time_to_{suffix}_wall_seconds"
            if gap_percent <= threshold and self.target_times[cpu_key] is None:
                self.target_times[cpu_key] = cpu_elapsed
                self.target_times[wall_key] = wall_elapsed
        optimum_tolerance = 1e-7 * max(1.0, abs(reference))
        if objective - reference <= optimum_tolerance:
            if self.target_times["time_to_optimum_cpu_seconds"] is None:
                self.target_times["time_to_optimum_cpu_seconds"] = cpu_elapsed
                self.target_times["time_to_optimum_wall_seconds"] = wall_elapsed

    def _record_result(self, assignment: Sequence[int], result: Any) -> None:
        self.evaluations += 1
        if result.feasible:
            self.feasible_evaluations += 1
            if (
                self.best_evaluation is None
                or result.objective < self.best_evaluation.objective - 1e-12
            ):
                self.best_assignment = tuple(int(bit) for bit in assignment)
                self.best_evaluation = result
                self._capture_target_times(float(result.objective))
                self.improvement_events.append(
                    {
                        "evaluations": self.evaluations,
                        "best_objective": float(result.objective),
                        "cpu_time_seconds": self.cpu_elapsed,
                        "wall_time_seconds": self.wall_elapsed,
                    }
                )
        if self.best_evaluation is not None:
            self.best_history.append(float(self.best_evaluation.objective))

    def evaluate(self, assignment: Sequence[int]) -> Any:
        if self.budget_elapsed >= self.time_budget_seconds:
            self.deadline_triggered = True
            # If initialization consumed the entire budget before the first
            # evaluator call, retain a feasible all-software incumbent. The
            # fallback validation call is explicitly counted, even though it
            # occurs after the cooperative deadline.
            if self.best_evaluation is None:
                fallback = self._problem.all_software_assignment()
                fallback_result = self._problem.evaluate(fallback)
                self._record_result(fallback, fallback_result)
                self.initialization_fallback_used = True
            raise _TimeBudgetReached
        result = self._problem.evaluate(assignment)
        self._record_result(assignment, result)
        if self.best_evaluation is None:
            raise RuntimeError("time-limited search has not yet found a feasible assignment")
        return result

    def interrupted_solution(self, algorithm: str, seed: int | None) -> Solution:
        if self.best_assignment is None or self.best_evaluation is None:
            raise ExperimentError("time budget expired before a feasible incumbent was recorded")
        return Solution(
            algorithm=algorithm,
            assignment=self.best_assignment,
            evaluation=self.best_evaluation,
            runtime_seconds=self.wall_elapsed,
            evaluations=self.evaluations,
            seed=seed,
            best_objective_history=tuple(self.best_history),
            feasible_evaluations=self.feasible_evaluations,
        )


def _sample_timing_events(
    events: Sequence[Mapping[str, float | int]], max_points: int
) -> list[dict[str, float | int]]:
    """Bound the stored time-to-target trace while retaining first/last events."""
    if not events:
        return []
    if len(events) <= max_points:
        indices = list(range(len(events)))
    else:
        indices = sorted(
            {
                round(position * (len(events) - 1) / (max_points - 1))
                for position in range(max_points)
            }
        )
    return [dict(events[index]) for index in indices]


def _stable_seed(base_seed: int, instance_id: str, run_index: int) -> int:
    """Derive a stable paired seed without relying on Python's salted hash()."""
    payload = f"{base_seed}|{instance_id}|{run_index}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:4], "big", signed=False)


def _block_order_seed(base_seed: int, instance_id: str, budget: int | float, run_index: int) -> int:
    payload = f"order|{base_seed}|{instance_id}|{budget}|{run_index}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:4], "big", signed=False)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_suite(suite_root: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest_path = suite_root / "manifest.json"
    if not manifest_path.is_file():
        raise ExperimentError(f"suite manifest not found: {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExperimentError(f"could not read suite manifest: {error}") from error

    if not isinstance(manifest, dict) or not isinstance(manifest.get("instances"), list):
        raise ExperimentError("suite manifest must contain an 'instances' list")
    entries = manifest["instances"]
    if not entries:
        raise ExperimentError("suite manifest contains no benchmark instances")

    required = {
        "instance_id",
        "path",
        "sha256",
        "n_tasks",
        "graph_family",
        "communication_profile",
        "area_profile",
        "replicate",
    }
    seen: set[str] = set()
    verified: list[dict[str, Any]] = []
    for entry in entries:
        missing = required - set(entry)
        if missing:
            raise ExperimentError(f"manifest entry missing fields: {sorted(missing)}")
        instance_id = str(entry["instance_id"])
        if instance_id in seen:
            raise ExperimentError(f"duplicate instance_id in suite manifest: {instance_id}")
        seen.add(instance_id)
        relative = Path(str(entry["path"]))
        if relative.is_absolute() or ".." in relative.parts:
            raise ExperimentError(f"unsafe instance path for {instance_id}: {relative}")
        instance_path = (suite_root / relative).resolve()
        root_resolved = suite_root.resolve()
        if root_resolved not in instance_path.parents:
            raise ExperimentError(f"instance path escapes suite root: {relative}")
        if not instance_path.is_file():
            raise ExperimentError(f"instance file missing for {instance_id}: {instance_path}")
        actual_hash = _sha256(instance_path)
        if actual_hash != entry["sha256"]:
            raise ExperimentError(f"SHA-256 mismatch for instance {instance_id}")
        verified_entry = dict(entry)
        verified_entry["_absolute_path"] = str(instance_path)
        verified.append(verified_entry)

    if manifest.get("design", {}).get("n_instances") not in (None, len(verified)):
        raise ExperimentError("manifest design.n_instances does not match its instance list")
    return manifest, verified


def _load_references(reference_path: Path | None) -> dict[str, dict[str, Any]]:
    if reference_path is None:
        return {}
    if not reference_path.is_file():
        raise ExperimentError(f"reference file not found: {reference_path}")
    try:
        payload = json.loads(reference_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExperimentError(f"could not read reference file: {error}") from error
    if not isinstance(payload, dict) or not isinstance(payload.get("references"), list):
        raise ExperimentError("reference file must contain a 'references' list")
    references: dict[str, dict[str, Any]] = {}
    for reference in payload["references"]:
        instance_id = str(reference["instance_id"])
        if instance_id in references:
            raise ExperimentError(f"duplicate exact reference for {instance_id}")
        if reference.get("optimality_proven") is not True:
            raise ExperimentError(f"reference is not proven optimal: {instance_id}")
        references[instance_id] = reference
    return references


def _sample_history(history: Sequence[float], max_points: int) -> list[dict[str, float | int]]:
    """Downsample a best-so-far trace to bounded, evenly spaced checkpoints."""
    if not history:
        return []
    if max_points < 2:
        raise ValueError("max_convergence_points must be at least 2")
    if len(history) <= max_points:
        indices = list(range(len(history)))
    else:
        indices = sorted(
            {
                round(position * (len(history) - 1) / (max_points - 1))
                for position in range(max_points)
            }
        )
    return [
        {"evaluations": index + 1, "best_objective": float(history[index])}
        for index in indices
    ]


def _invoke_algorithm(
    algorithm: str,
    problem: Any,
    budget: int,
    seed: int,
    parameters: Mapping[str, Any],
) -> Solution:
    if algorithm not in ALGORITHM_FUNCTIONS:
        raise ExperimentError(f"unknown algorithm: {algorithm}")
    function = ALGORITHM_FUNCTIONS[algorithm]
    kwargs = dict(parameters)
    if FORBIDDEN_PARAMETER_OVERRIDES.intersection(kwargs):
        raise ExperimentError("algorithm parameters must not override seed or max_evaluations")
    kwargs["max_evaluations"] = budget
    if algorithm not in DETERMINISTIC_ALGORITHMS:
        kwargs["seed"] = seed
    return function(problem, **kwargs)


def _empirical_clock_step_ns(clock: Callable[[], int], samples: int = 2048) -> dict[str, int | None]:
    """Estimate observed clock granularity without assuming the advertised resolution."""
    previous = clock()
    positive_deltas: list[int] = []
    for _ in range(samples):
        current = clock()
        delta = current - previous
        if delta > 0:
            positive_deltas.append(int(delta))
        previous = current
    if not positive_deltas:
        return {
            "samples": samples,
            "positive_steps": 0,
            "minimum_positive_step_ns": None,
            "median_positive_step_ns": None,
        }
    ordered = sorted(positive_deltas)
    middle = len(ordered) // 2
    median_delta = (
        ordered[middle]
        if len(ordered) % 2
        else (ordered[middle - 1] + ordered[middle]) // 2
    )
    return {
        "samples": samples,
        "positive_steps": len(ordered),
        "minimum_positive_step_ns": ordered[0],
        "median_positive_step_ns": int(median_delta),
    }


def _environment_metadata() -> dict[str, Any]:
    try:
        package_version = importlib.metadata.version("hwsw-partitioning-benchmark")
    except importlib.metadata.PackageNotFoundError:
        package_version = "source-checkout"

    try:
        scipy_version = importlib.metadata.version("scipy")
    except importlib.metadata.PackageNotFoundError:
        scipy_version = None

    try:
        git_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=2,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        git_commit = None

    return {
        "package_version": package_version,
        "python_version": sys.version,
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "logical_cpu_count": os.cpu_count(),
        "clock_metadata": {
            name: {
                "implementation": time.get_clock_info(name).implementation,
                "resolution_seconds": time.get_clock_info(name).resolution,
                "monotonic": time.get_clock_info(name).monotonic,
                "adjustable": time.get_clock_info(name).adjustable,
            }
            for name in ("perf_counter", "process_time")
        },
        "clock_integer_apis": {
            "wall_time": "time.perf_counter_ns",
            "cpu_time": "time.process_time_ns",
        },
        "empirical_clock_granularity": {
            "perf_counter_ns": _empirical_clock_step_ns(time.perf_counter_ns),
            "process_time_ns": _empirical_clock_step_ns(time.process_time_ns),
        },
        "native_thread_environment": {
            name: os.environ.get(name)
            for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
        },
        "scipy_version": scipy_version,
        "git_commit": git_commit,
    }


def _record_from_solution(
    *,
    solution: Solution,
    problem: Any,
    entry: Mapping[str, Any],
    algorithm: str,
    budget: int | float,
    evaluation_limit: int,
    budget_mode: str,
    run_index: int,
    seed: int | None,
    parameters: Mapping[str, Any],
    reference: Mapping[str, Any] | None,
    max_convergence_points: int,
) -> dict[str, Any]:
    if solution.evaluations > evaluation_limit:
        raise ExperimentError(
            f"{algorithm} exceeded its evaluation safety cap: "
            f"{solution.evaluations} > {evaluation_limit}"
        )
    if solution.evaluations < 1 or solution.feasible_evaluations < 1:
        raise ExperimentError(f"{algorithm} returned invalid evaluation counters")
    if solution.feasible_evaluations > solution.evaluations:
        raise ExperimentError(f"{algorithm} returned inconsistent feasible-evaluation count")
    if len(solution.assignment) != int(entry["n_tasks"]):
        raise ExperimentError(f"{algorithm} returned assignment of incorrect length")

    # Re-evaluate the reported assignment independently through the canonical
    # model. This prevents a solver wrapper or optimizer from accidentally
    # returning a stale or inconsistent Evaluation object.
    canonical_evaluation = problem.evaluate(solution.assignment)
    if not canonical_evaluation.feasible:
        raise ExperimentError(f"{algorithm} returned an infeasible incumbent")
    for field_name in (
        "objective", "execution_cost", "communication_cost", "hardware_area"
    ):
        reported = float(getattr(solution.evaluation, field_name))
        canonical = float(getattr(canonical_evaluation, field_name))
        if not math.isclose(reported, canonical, rel_tol=1e-9, abs_tol=1e-8):
            raise ExperimentError(
                f"{algorithm} returned inconsistent {field_name}: "
                f"reported={reported}, canonical={canonical}"
            )

    if solution.best_objective_history:
        if len(solution.best_objective_history) != solution.evaluations:
            raise ExperimentError(
                f"{algorithm} returned a history inconsistent with its evaluation count"
            )
        history = solution.best_objective_history
        if any(history[index] > history[index - 1] + 1e-9 for index in range(1, len(history))):
            raise ExperimentError(f"{algorithm} returned a non-monotonic best-so-far history")
        if not math.isclose(
            float(history[-1]), canonical_evaluation.objective, rel_tol=1e-9, abs_tol=1e-8
        ):
            raise ExperimentError(f"{algorithm} history does not end at its reported incumbent")

    objective = float(canonical_evaluation.objective)
    reference_objective: float | None = None
    optimality_gap_percent: float | None = None
    reached_reference = None
    if reference is not None:
        if reference.get("instance_sha256") != entry["sha256"]:
            raise ExperimentError(f"exact reference hash mismatch for {entry['instance_id']}")
        reference_objective = float(reference["objective"])
        absolute_gap = objective - reference_objective
        tolerance = 1e-7 * max(1.0, abs(reference_objective))
        if absolute_gap < -tolerance:
            raise ExperimentError(
                f"{algorithm} appears to beat the proven optimum for {entry['instance_id']}"
            )
        optimality_gap_percent = max(0.0, absolute_gap) / max(
            abs(reference_objective), 1e-12
        ) * 100.0
        reached_reference = absolute_gap <= tolerance

    return {
        "record_schema_version": (
            TIME_RUN_SCHEMA_VERSION if budget_mode in {"cpu_time", "wall_time"} else RUN_SCHEMA_VERSION
        ),
        "status": "success",
        "instance_id": entry["instance_id"],
        "instance_sha256": entry["sha256"],
        "n_tasks": int(entry["n_tasks"]),
        "n_edges": int(entry.get("n_edges", 0)),
        "graph_family": entry["graph_family"],
        "communication_profile": entry["communication_profile"],
        "area_profile": entry["area_profile"],
        "replicate": int(entry["replicate"]),
        "algorithm": algorithm,
        "algorithm_kind": (
            "deterministic" if algorithm in DETERMINISTIC_ALGORITHMS else "stochastic"
        ),
        "budget": budget,
        "budget_mode": budget_mode,
        "budget_unit": (
            "cpu_seconds" if budget_mode == "cpu_time" else
            "wall_seconds" if budget_mode == "wall_time" else
            "objective_evaluations"
        ),
        "budget_value": budget,
        "run_index": run_index,
        "seed": seed,
        "parameters": dict(parameters),
        "objective": objective,
        "execution_cost": float(canonical_evaluation.execution_cost),
        "communication_cost": float(canonical_evaluation.communication_cost),
        "hardware_area": float(canonical_evaluation.hardware_area),
        "hardware_area_limit": float(entry.get("_hw_area_limit", float("nan"))),
        "feasible": bool(solution.evaluation.feasible),
        "evaluations_used": int(solution.evaluations),
        "canonical_validation_calls": 1,
        "budget_utilization": (
            float(solution.evaluations / budget) if budget_mode == "evaluations" else None
        ),
        "feasible_evaluations": int(solution.feasible_evaluations),
        "candidate_feasibility_rate": float(
            solution.feasible_evaluations / solution.evaluations
        ),
        "runtime_seconds": float(solution.runtime_seconds),
        "cpu_time_seconds": None,
        "cpu_time_budget_seconds": None,
        "cpu_time_utilization": None,
        "cpu_time_overshoot_seconds": None,
        "wall_time_seconds": float(solution.runtime_seconds),
        "wall_time_budget_seconds": None,
        "wall_time_utilization": None,
        "wall_time_overshoot_seconds": None,
        "primary_time_clock": None,
        "primary_time_seconds": None,
        "primary_time_budget_seconds": None,
        "primary_time_utilization": None,
        "primary_time_overshoot_seconds": None,
        "initialization_fallback_used": None,
        "stop_reason": (
            "evaluation_budget" if budget_mode == "evaluations" and solution.evaluations >= budget
            else "algorithm_terminated"
        ),
        "time_to_1pct_cpu_seconds": None,
        "time_to_0_5pct_cpu_seconds": None,
        "time_to_0_1pct_cpu_seconds": None,
        "time_to_optimum_cpu_seconds": None,
        "time_to_1pct_wall_seconds": None,
        "time_to_0_5pct_wall_seconds": None,
        "time_to_0_1pct_wall_seconds": None,
        "time_to_optimum_wall_seconds": None,
        "convergence_timing": [],
        "reference_objective": reference_objective,
        "optimality_gap_percent": optimality_gap_percent,
        "reached_proven_optimum": reached_reference,
        "assignment_bits": "".join(str(int(bit)) for bit in solution.assignment),
        "convergence": _sample_history(solution.best_objective_history, max_convergence_points),
        "error_type": None,
        "error_message": None,
    }


def _finite_number(value: Any) -> float | None:
    if value is None:
        return None
    numeric = float(value)
    return numeric if math.isfinite(numeric) else None


def _record_failure(
    *,
    entry: Mapping[str, Any],
    algorithm: str,
    budget: int | float,
    budget_mode: str,
    run_index: int,
    seed: int | None,
    parameters: Mapping[str, Any],
    error: Exception,
    reference: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "record_schema_version": (
            TIME_RUN_SCHEMA_VERSION if budget_mode in {"cpu_time", "wall_time"} else RUN_SCHEMA_VERSION
        ),
        "status": "failed",
        "instance_id": entry["instance_id"],
        "instance_sha256": entry["sha256"],
        "n_tasks": int(entry["n_tasks"]),
        "n_edges": int(entry.get("n_edges", 0)),
        "graph_family": entry["graph_family"],
        "communication_profile": entry["communication_profile"],
        "area_profile": entry["area_profile"],
        "replicate": int(entry["replicate"]),
        "algorithm": algorithm,
        "algorithm_kind": (
            "deterministic" if algorithm in DETERMINISTIC_ALGORITHMS else "stochastic"
        ),
        "budget": budget,
        "budget_mode": budget_mode,
        "budget_unit": (
            "cpu_seconds" if budget_mode == "cpu_time" else
            "wall_seconds" if budget_mode == "wall_time" else
            "objective_evaluations"
        ),
        "budget_value": budget,
        "run_index": run_index,
        "seed": seed,
        "parameters": dict(parameters),
        "objective": None,
        "execution_cost": None,
        "communication_cost": None,
        "hardware_area": None,
        "hardware_area_limit": _finite_number(entry.get("_hw_area_limit")),
        "feasible": False,
        "evaluations_used": None,
        "canonical_validation_calls": 0,
        "budget_utilization": None,
        "feasible_evaluations": None,
        "candidate_feasibility_rate": None,
        "runtime_seconds": None,
        "cpu_time_seconds": None,
        "cpu_time_budget_seconds": None,
        "cpu_time_utilization": None,
        "cpu_time_overshoot_seconds": None,
        "wall_time_seconds": None,
        "wall_time_budget_seconds": None,
        "wall_time_utilization": None,
        "wall_time_overshoot_seconds": None,
        "primary_time_clock": None,
        "primary_time_seconds": None,
        "primary_time_budget_seconds": None,
        "primary_time_utilization": None,
        "primary_time_overshoot_seconds": None,
        "initialization_fallback_used": None,
        "stop_reason": "failed",
        "time_to_1pct_cpu_seconds": None,
        "time_to_0_5pct_cpu_seconds": None,
        "time_to_0_1pct_cpu_seconds": None,
        "time_to_optimum_cpu_seconds": None,
        "time_to_1pct_wall_seconds": None,
        "time_to_0_5pct_wall_seconds": None,
        "time_to_0_1pct_wall_seconds": None,
        "time_to_optimum_wall_seconds": None,
        "convergence_timing": [],
        "reference_objective": (
            _finite_number(reference.get("objective")) if reference is not None else None
        ),
        "optimality_gap_percent": None,
        "reached_proven_optimum": None,
        "assignment_bits": None,
        "convergence": [],
        "error_type": type(error).__name__,
        "error_message": str(error),
    }


def _mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _median(values: Sequence[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _sample_std(values: Sequence[float]) -> float | None:
    if len(values) < 2:
        return None
    average = sum(values) / len(values)
    return math.sqrt(sum((value - average) ** 2 for value in values) / (len(values) - 1))


def _summarize_group(records: Sequence[Mapping[str, Any]], keys: Sequence[str]) -> dict[str, Any]:
    successful = [record for record in records if record.get("status") == "success"]
    objectives = [float(record["objective"]) for record in successful]
    runtimes = [float(record["runtime_seconds"]) for record in successful]
    evals = [float(record["evaluations_used"]) for record in successful]
    gaps = [
        float(record["optimality_gap_percent"])
        for record in successful
        if record.get("optimality_gap_percent") is not None
    ]
    cpu_times = [
        float(record["cpu_time_seconds"])
        for record in successful
        if record.get("cpu_time_seconds") is not None
    ]
    cpu_utilizations = [
        float(record["cpu_time_utilization"])
        for record in successful
        if record.get("cpu_time_utilization") is not None
    ]
    cpu_overshoots = [
        float(record["cpu_time_overshoot_seconds"])
        for record in successful
        if record.get("cpu_time_overshoot_seconds") is not None
    ]
    target_time_fields = (
        "time_to_1pct_cpu_seconds", "time_to_0_5pct_cpu_seconds",
        "time_to_0_1pct_cpu_seconds", "time_to_optimum_cpu_seconds",
    )
    total_evaluations = sum(int(record["evaluations_used"]) for record in successful)
    total_feasible_evaluations = sum(
        int(record["feasible_evaluations"]) for record in successful
    )
    candidate_feasibility_rates = [
        float(record["candidate_feasibility_rate"])
        for record in successful
        if record.get("candidate_feasibility_rate") is not None
    ]
    reached = [record for record in successful if record.get("reached_proven_optimum") is not None]
    result: dict[str, Any] = {key: records[0].get(key) for key in keys}
    result.update(
        {
            "n_runs": len(records),
            "n_successful": len(successful),
            "n_failed": len(records) - len(successful),
            "run_success_rate": len(successful) / len(records) if records else None,
            "candidate_feasibility_rate_pooled": (
                total_feasible_evaluations / total_evaluations if total_evaluations else None
            ),
            "candidate_feasibility_rate_mean": _mean(candidate_feasibility_rates),
            "candidate_feasibility_rate_std": _sample_std(candidate_feasibility_rates),
            "objective_mean": _mean(objectives),
            "objective_median": _median(objectives),
            "objective_std": _sample_std(objectives),
            "objective_min": min(objectives) if objectives else None,
            "objective_max": max(objectives) if objectives else None,
            "runtime_mean_seconds": _mean(runtimes),
            "runtime_median_seconds": _median(runtimes),
            "runtime_std_seconds": _sample_std(runtimes),
            "cpu_time_mean_seconds": _mean(cpu_times),
            "cpu_time_median_seconds": _median(cpu_times),
            "cpu_time_std_seconds": _sample_std(cpu_times),
            "cpu_time_utilization_median": _median(cpu_utilizations),
            "cpu_time_overshoot_median_seconds": _median(cpu_overshoots),
            "n_initialization_fallbacks": sum(
                bool(record.get("initialization_fallback_used")) for record in successful
            ),
            "evaluations_mean": _mean(evals),
            "evaluations_median": _median(evals),
            "optimality_gap_mean_percent": _mean(gaps),
            "optimality_gap_median_percent": _median(gaps),
            "optimality_gap_std_percent": _sample_std(gaps),
            "reference_reach_rate": (
                sum(bool(record["reached_proven_optimum"]) for record in reached) / len(reached)
                if reached
                else None
            ),
            "n_with_exact_reference": len(reached),
            **{
                f"{field}_median": _median([
                    float(record[field]) for record in successful
                    if record.get(field) is not None
                ])
                for field in target_time_fields
            },
            **{
                f"{field}_hit_rate": (
                    sum(record.get(field) is not None for record in successful)
                    / len(successful) if successful else None
                )
                for field in target_time_fields
            },
        }
    )
    return result


def _group_records(
    records: Sequence[dict[str, Any]], keys: Sequence[str]
) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for record in records:
        group_key = tuple(record.get(key) for key in keys)
        groups.setdefault(group_key, []).append(record)
    summaries = [_summarize_group(group, keys) for group in groups.values()]
    return sorted(
        summaries,
        key=lambda row: tuple(str(row.get(key, "")) for key in keys),
    )


def _write_csv(path: Path, records: Sequence[Mapping[str, Any]], fieldnames: Sequence[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(fieldnames), extrasaction="ignore")
        writer.writeheader()
        for record in records:
            writer.writerow(record)


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def run_experiment(
    *,
    suite_root: str | Path,
    output_dir: str | Path,
    algorithms: Sequence[str] = DEFAULT_ALGORITHMS,
    budgets: Sequence[int] | None = (1_000,),
    budget_mode: str = "evaluations",
    time_budgets_seconds: Sequence[float] | None = None,
    max_evaluations_safety_cap: int = 5_000_000,
    n_runs: int = 30,
    deterministic_timing_repeats: int | None = None,
    base_seed: int = 20261029,
    graph_families: Sequence[str] | None = None,
    task_sizes: Sequence[int] | None = None,
    communication_profiles: Sequence[str] | None = None,
    area_profiles: Sequence[str] | None = None,
    instance_ids: Sequence[str] | None = None,
    exclude_instance_ids_file: str | Path | None = None,
    limit_instances: int | None = None,
    reference_path: str | Path | None = None,
    algorithm_params: Mapping[str, Mapping[str, Any]] | None = None,
    max_convergence_points: int = 51,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Run a controlled experiment and write raw records plus summaries.

    ``budget_mode="evaluations"`` retains the historical fixed evaluator-call
    cap. ``budget_mode="cpu_time"`` uses process CPU time and
    ``budget_mode="wall_time"`` uses elapsed time from ``perf_counter_ns``.
    Both time modes check the selected deadline before each objective
    evaluation, retain a feasible incumbent, and record deadline overshoot.
    The evaluation safety cap remains a secondary guard.

    Stochastic algorithms use paired SHA-256-derived seeds. In evaluation mode,
    deterministic algorithms run once per instance/budget. In either time mode,
    deterministic algorithms are repeated ``deterministic_timing_repeats``
    times to estimate timing variability. Their repeated outputs are not
    independent solution-quality observations.
    """
    suite_root = Path(suite_root)
    output_dir = Path(output_dir)
    if output_dir.exists() and output_dir.is_file():
        raise ExperimentError(f"output_dir must be a directory, not a file: {output_dir}")
    if output_dir.exists() and any(output_dir.iterdir()) and not overwrite:
        raise ExperimentError(
            f"output directory is not empty: {output_dir}; "
            "use overwrite=True or choose another path"
        )
    if not algorithms or len(set(algorithms)) != len(algorithms):
        raise ExperimentError("algorithms must be a non-empty sequence without duplicates")
    unknown = set(algorithms) - set(ALGORITHM_FUNCTIONS)
    if unknown:
        raise ExperimentError(f"unknown algorithms: {sorted(unknown)}")
    if budget_mode not in {"evaluations", "cpu_time", "wall_time"}:
        raise ExperimentError("budget_mode must be 'evaluations', 'cpu_time' or 'wall_time'")

    if budget_mode == "evaluations":
        if time_budgets_seconds is not None:
            raise ExperimentError("time_budgets_seconds is only valid in a time-budget mode")
        if not budgets or any(
            isinstance(value, bool) or not isinstance(value, int) or value < 1
            for value in budgets
        ):
            raise ExperimentError("evaluation budgets must be positive integers")
        if len(set(budgets)) != len(budgets):
            raise ExperimentError("evaluation budgets must not contain duplicates")
        selected_budgets: list[int | float] = list(budgets)
        primary_budgets = list(budgets)
        budget_unit = "objective_evaluations"
    else:
        if not time_budgets_seconds:
            raise ExperimentError(f"{budget_mode} mode requires time_budgets_seconds")
        normalized_time_budgets: list[float] = []
        for value in time_budgets_seconds:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or float(value) <= 0
            ):
                raise ExperimentError("time budgets must be finite positive seconds")
            normalized_time_budgets.append(float(value))
        if len(set(normalized_time_budgets)) != len(normalized_time_budgets):
            raise ExperimentError("time budgets must not contain duplicates")
        if (
            isinstance(max_evaluations_safety_cap, bool)
            or not isinstance(max_evaluations_safety_cap, int)
            or max_evaluations_safety_cap < 1
        ):
            raise ExperimentError("max_evaluations_safety_cap must be a positive integer")
        selected_budgets = normalized_time_budgets
        primary_budgets = normalized_time_budgets
        budget_unit = "cpu_seconds" if budget_mode == "cpu_time" else "wall_seconds"

    if isinstance(n_runs, bool) or not isinstance(n_runs, int) or n_runs < 1:
        raise ExperimentError("n_runs must be a positive integer")
    if deterministic_timing_repeats is not None and (
        isinstance(deterministic_timing_repeats, bool)
        or not isinstance(deterministic_timing_repeats, int)
        or deterministic_timing_repeats < 1
    ):
        raise ExperimentError("deterministic_timing_repeats must be a positive integer when supplied")
    if budget_mode == "wall_time":
        effective_deterministic_repeats = deterministic_timing_repeats or 5
    elif budget_mode == "cpu_time":
        # Preserve the original M7 default (same repetition count for deterministic
        # and stochastic methods) unless the caller explicitly overrides it.
        effective_deterministic_repeats = deterministic_timing_repeats or n_runs
    else:
        effective_deterministic_repeats = 1
    if isinstance(base_seed, bool) or not isinstance(base_seed, int):
        raise ExperimentError("base_seed must be an integer")
    if limit_instances is not None and (
        isinstance(limit_instances, bool)
        or not isinstance(limit_instances, int)
        or limit_instances < 1
    ):
        raise ExperimentError("limit_instances must be a positive integer")
    if (
        isinstance(max_convergence_points, bool)
        or not isinstance(max_convergence_points, int)
        or max_convergence_points < 2
    ):
        raise ExperimentError("max_convergence_points must be an integer of at least 2")

    manifest, entries = _load_suite(suite_root)
    filters = (
        ("graph_family", graph_families),
        ("n_tasks", task_sizes),
        ("communication_profile", communication_profiles),
        ("area_profile", area_profiles),
        ("instance_id", instance_ids),
    )
    selected: list[dict[str, Any]] = []
    for entry in entries:
        include = True
        for key, allowed in filters:
            if allowed is None:
                continue
            value = int(entry[key]) if key == "n_tasks" else str(entry[key])
            normalized = (
                {int(item) for item in allowed}
                if key == "n_tasks"
                else {str(item) for item in allowed}
            )
            if value not in normalized:
                include = False
                break
        if include:
            selected.append(entry)
    excluded_ids: set[str] = set()
    exclusion_file_sha256: str | None = None
    if exclude_instance_ids_file is not None:
        exclusion_path = Path(exclude_instance_ids_file)
        if not exclusion_path.is_file():
            raise ExperimentError(f"exclusion file not found: {exclusion_path}")
        exclusion_file_sha256 = _sha256(exclusion_path)
        exclusion_lines = [
            line.strip()
            for line in exclusion_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        excluded_ids = set(exclusion_lines)
        if len(exclusion_lines) != len(excluded_ids):
            raise ExperimentError("exclusion file contains duplicate instance IDs")
        if not excluded_ids:
            raise ExperimentError("exclusion file contains no instance IDs")
        manifest_ids = {str(entry["instance_id"]) for entry in entries}
        unknown_exclusions = excluded_ids - manifest_ids
        if unknown_exclusions:
            raise ExperimentError(
                "exclusion file contains IDs absent from the suite: "
                + ", ".join(sorted(unknown_exclusions)[:10])
            )
        selected_before_exclusion = {str(entry["instance_id"]) for entry in selected}
        excluded_selected = excluded_ids & selected_before_exclusion
        if not excluded_selected:
            raise ExperimentError("exclusion file does not match any filtered benchmark instances")
        selected = [entry for entry in selected if str(entry["instance_id"]) not in excluded_ids]
    else:
        excluded_selected = set()
    if limit_instances is not None:
        selected = selected[:limit_instances]
    if not selected:
        raise ExperimentError("filters and pre-run exclusions selected no benchmark instances")

    references = _load_references(Path(reference_path) if reference_path is not None else None)
    if reference_path is not None:
        reference_payload = json.loads(Path(reference_path).read_text(encoding="utf-8"))
        if reference_payload.get("suite_id") not in (None, manifest.get("suite_id")):
            raise ExperimentError("exact-reference file belongs to a different benchmark suite")
        if reference_payload.get("model_version") not in (None, manifest.get("model_version")):
            raise ExperimentError("exact-reference file uses a different problem model version")
    params: dict[str, dict[str, Any]] = {
        name: dict(values) for name, values in DEFAULT_ALGORITHM_PARAMS.items()
    }
    if algorithm_params:
        for name, values in algorithm_params.items():
            if name not in ALGORITHM_FUNCTIONS:
                raise ExperimentError(f"algorithm parameters supplied for unknown method: {name}")
            if not isinstance(values, Mapping):
                raise ExperimentError(f"parameters for {name} must be an object/mapping")
            if FORBIDDEN_PARAMETER_OVERRIDES.intersection(values):
                raise ExperimentError(
                    f"parameters for {name} must not override seed or max_evaluations"
                )
            params[name].update(dict(values))

    output_dir.mkdir(parents=True, exist_ok=True)
    raw_path = output_dir / "run_results.jsonl"
    csv_path = output_dir / "run_results.csv"
    convergence_path = output_dir / "convergence.jsonl"
    started_utc = datetime.now(timezone.utc).isoformat()
    config = {
        "run_schema_version": (
            TIME_RUN_SCHEMA_VERSION if budget_mode in {"cpu_time", "wall_time"} else RUN_SCHEMA_VERSION
        ),
        "budget_mode": budget_mode,
        "suite_id": manifest.get("suite_id"),
        "suite_version": manifest.get("suite_version"),
        "suite_root": str(suite_root),
        "suite_manifest_sha256": _sha256(suite_root / "manifest.json"),
        "algorithms": list(algorithms),
        "algorithm_parameters": {name: params[name] for name in algorithms},
        "budgets_objective_evaluations": (
            list(primary_budgets) if budget_mode == "evaluations" else None
        ),
        "budgets_cpu_time_seconds": (
            list(primary_budgets) if budget_mode == "cpu_time" else None
        ),
        "budgets_wall_time_seconds": (
            list(primary_budgets) if budget_mode == "wall_time" else None
        ),
        "primary_time_clock": (
            "time.process_time_ns" if budget_mode == "cpu_time" else
            "time.perf_counter_ns" if budget_mode == "wall_time" else None
        ),
        "max_evaluations_safety_cap": (
            max_evaluations_safety_cap if budget_mode in {"cpu_time", "wall_time"} else None
        ),
        "n_runs_per_stochastic_algorithm": n_runs,
        "n_runs_per_deterministic_algorithm": (
            effective_deterministic_repeats
        ),
        "exclude_instance_ids_file_sha256": exclusion_file_sha256,
        "excluded_instance_ids": sorted(excluded_selected),
        "n_excluded_instances": len(excluded_selected),
        "deterministic_algorithms_run_once": (
            sorted(DETERMINISTIC_ALGORITHMS.intersection(algorithms))
            if budget_mode == "evaluations" else []
        ),
        "deterministic_timing_repetitions": (
            effective_deterministic_repeats if budget_mode in {"cpu_time", "wall_time"} else 0
        ),
        "base_seed": base_seed,
        "paired_seed_policy": (
            "same derived seed across stochastic algorithms and budget levels for each "
            "instance/run index; stable SHA-256 derivation"
        ),
        "algorithm_order_policy": (
            "deterministically shuffled within each instance/budget/run block"
        ),
        "selected_instance_ids": [entry["instance_id"] for entry in selected],
        "n_selected_instances": len(selected),
        "reference_file": str(reference_path) if reference_path is not None else None,
        "reference_file_sha256": (
            _sha256(Path(reference_path)) if reference_path is not None else None
        ),
        "max_convergence_points": max_convergence_points,
        "primary_budget": (
            (
                "process CPU-time deadline in seconds using process_time_ns, with a secondary "
                "objective-evaluation safety cap and cooperative evaluation-boundary checks"
                if budget_mode == "cpu_time" else
                "elapsed wall-time deadline in seconds using perf_counter_ns, with a secondary "
                "objective-evaluation safety cap and cooperative evaluation-boundary checks"
            )
            if budget_mode in {"cpu_time", "wall_time"}
            else "objective-evaluation cap; deterministic local-search methods may "
            "stop earlier when their search terminates"
        ),
        "runtime_policy": (
            (
                "process CPU time is the primary budget; elapsed wall time is secondary; serial "
                "runs on an otherwise idle process are required"
                if budget_mode == "cpu_time" else
                "perf_counter wall time is the primary budget and includes waiting/preemption; "
                "record process CPU time as a secondary diagnostic; run serially on an otherwise "
                "idle machine"
            )
            if budget_mode in {"cpu_time", "wall_time"}
            else "recorded wall-clock runtime; no wall-clock cutoff is enforced"
        ),
    }
    metadata = {
        "status": "running",
        "started_utc": started_utc,
        "config": config,
        "environment": _environment_metadata(),
    }
    _write_json(output_dir / "experiment_metadata.json", metadata)

    record_count = 0
    failure_count = 0
    run_records: list[dict[str, Any]] = []
    try:
        with raw_path.open("w", encoding="utf-8") as raw_file, convergence_path.open(
            "w", encoding="utf-8"
        ) as convergence_file:
            for entry in selected:
                problem, _ = load_problem_json(entry["_absolute_path"])
                entry_with_area = dict(entry)
                entry_with_area["_hw_area_limit"] = problem.hw_area_limit
                reference = references.get(str(entry["instance_id"]))
                if reference is not None and reference.get("instance_sha256") != entry["sha256"]:
                    raise ExperimentError(f"exact reference is stale for {entry['instance_id']}")

                for budget in selected_budgets:
                    max_run_count = max(
                        n_runs,
                        effective_deterministic_repeats,
                    )
                    for run_index in range(max_run_count):
                        run_seed = _stable_seed(base_seed, str(entry["instance_id"]), run_index)
                        order = list(algorithms)
                        order_seed = _block_order_seed(base_seed, str(entry["instance_id"]), budget, run_index)
                        random.Random(order_seed).shuffle(order)
                        for algorithm in order:
                            if algorithm in DETERMINISTIC_ALGORITHMS:
                                algorithm_run_count = (
                                    effective_deterministic_repeats
                                )
                            else:
                                algorithm_run_count = n_runs
                            if run_index >= algorithm_run_count:
                                continue
                            seed_value = None if algorithm in DETERMINISTIC_ALGORITHMS else run_seed
                            parameters = params[algorithm]
                            timed_problem: _TimeBudgetedProblem | None = None
                            try:
                                if budget_mode in {"cpu_time", "wall_time"}:
                                    ref_objective = (
                                        float(reference["objective"]) if reference is not None else None
                                    )
                                    timed_problem = _TimeBudgetedProblem(
                                        problem,
                                        float(budget),
                                        ref_objective,
                                        budget_clock=budget_mode,
                                    )
                                    try:
                                        solution = _invoke_algorithm(
                                            algorithm,
                                            timed_problem,
                                            max_evaluations_safety_cap,
                                            run_seed,
                                            parameters,
                                        )
                                    except _TimeBudgetReached:
                                        solution = timed_problem.interrupted_solution(
                                            algorithm, seed_value
                                        )
                                    evaluation_limit = max_evaluations_safety_cap
                                else:
                                    solution = _invoke_algorithm(
                                        algorithm, problem, int(budget), run_seed, parameters
                                    )
                                    evaluation_limit = int(budget)

                                record = _record_from_solution(
                                    solution=solution,
                                    problem=problem,
                                    entry=entry_with_area,
                                    algorithm=algorithm,
                                    budget=budget,
                                    evaluation_limit=evaluation_limit,
                                    budget_mode=budget_mode,
                                    run_index=run_index,
                                    seed=seed_value,
                                    parameters=parameters,
                                    reference=reference,
                                    max_convergence_points=max_convergence_points,
                                )
                                if budget_mode in {"cpu_time", "wall_time"} and timed_problem is not None:
                                    cpu_elapsed = float(timed_problem.cpu_elapsed)
                                    wall_elapsed = float(timed_problem.wall_elapsed)
                                    primary_elapsed = float(timed_problem.budget_elapsed)
                                    overshoot = max(0.0, primary_elapsed - float(budget))
                                    if timed_problem.deadline_triggered:
                                        stop_reason = f"{budget_mode}_deadline"
                                    elif solution.evaluations >= max_evaluations_safety_cap:
                                        stop_reason = "evaluation_safety_cap"
                                    elif primary_elapsed >= float(budget):
                                        stop_reason = f"{budget_mode}_deadline_overshoot"
                                    else:
                                        stop_reason = "algorithm_terminated"
                                    record.update(
                                        {
                                            "runtime_seconds": wall_elapsed,
                                            "wall_time_seconds": wall_elapsed,
                                            "cpu_time_seconds": cpu_elapsed,
                                            "cpu_time_budget_seconds": float(budget) if budget_mode == "cpu_time" else None,
                                            "cpu_time_utilization": cpu_elapsed / float(budget) if budget_mode == "cpu_time" else None,
                                            "cpu_time_overshoot_seconds": max(0.0, cpu_elapsed - float(budget)) if budget_mode == "cpu_time" else None,
                                            "wall_time_budget_seconds": float(budget) if budget_mode == "wall_time" else None,
                                            "wall_time_utilization": wall_elapsed / float(budget) if budget_mode == "wall_time" else None,
                                            "wall_time_overshoot_seconds": max(0.0, wall_elapsed - float(budget)) if budget_mode == "wall_time" else None,
                                            "primary_time_clock": "process_time_ns" if budget_mode == "cpu_time" else "perf_counter_ns",
                                            "primary_time_seconds": primary_elapsed,
                                            "primary_time_budget_seconds": float(budget),
                                            "primary_time_utilization": primary_elapsed / float(budget),
                                            "primary_time_overshoot_seconds": overshoot,
                                            "initialization_fallback_used": timed_problem.initialization_fallback_used,
                                            "stop_reason": stop_reason,
                                            **timed_problem.target_times,
                                            "convergence_timing": _sample_timing_events(
                                                timed_problem.improvement_events,
                                                max_convergence_points,
                                            ),
                                        }
                                    )
                            except Exception as error:  # retain failed runs in the archive
                                record = _record_failure(
                                    entry=entry_with_area,
                                    algorithm=algorithm,
                                    budget=budget,
                                    budget_mode=budget_mode,
                                    run_index=run_index,
                                    seed=seed_value,
                                    parameters=parameters,
                                    error=error,
                                    reference=reference,
                                )
                                if budget_mode in {"cpu_time", "wall_time"} and timed_problem is not None:
                                    cpu_elapsed = timed_problem.cpu_elapsed
                                    wall_elapsed = timed_problem.wall_elapsed
                                    primary_elapsed = timed_problem.budget_elapsed
                                    record.update(
                                        {
                                            "runtime_seconds": wall_elapsed,
                                            "wall_time_seconds": wall_elapsed,
                                            "cpu_time_seconds": cpu_elapsed,
                                            "cpu_time_budget_seconds": float(budget) if budget_mode == "cpu_time" else None,
                                            "cpu_time_utilization": cpu_elapsed / float(budget) if budget_mode == "cpu_time" else None,
                                            "cpu_time_overshoot_seconds": max(0.0, cpu_elapsed - float(budget)) if budget_mode == "cpu_time" else None,
                                            "wall_time_budget_seconds": float(budget) if budget_mode == "wall_time" else None,
                                            "wall_time_utilization": wall_elapsed / float(budget) if budget_mode == "wall_time" else None,
                                            "wall_time_overshoot_seconds": max(0.0, wall_elapsed - float(budget)) if budget_mode == "wall_time" else None,
                                            "primary_time_clock": "process_time_ns" if budget_mode == "cpu_time" else "perf_counter_ns",
                                            "primary_time_seconds": primary_elapsed,
                                            "primary_time_budget_seconds": float(budget),
                                            "primary_time_utilization": primary_elapsed / float(budget),
                                            "primary_time_overshoot_seconds": max(0.0, primary_elapsed - float(budget)),
                                            "initialization_fallback_used": timed_problem.initialization_fallback_used,
                                            "stop_reason": "failed",
                                            **timed_problem.target_times,
                                            "convergence_timing": _sample_timing_events(
                                                timed_problem.improvement_events,
                                                max_convergence_points,
                                            ),
                                        }
                                    )
                                failure_count += 1
                            record["run_order_index"] = order.index(algorithm)
                            raw_line = json.dumps(record, sort_keys=True, allow_nan=False)
                            raw_file.write(raw_line + "\n")
                            raw_file.flush()
                            scalar_record = {
                                key: value
                                for key, value in record.items()
                                if key not in {"convergence", "convergence_timing"}
                            }
                            run_records.append(scalar_record)
                            if record["status"] == "success":
                                for point in record["convergence"]:
                                    convergence_file.write(
                                        json.dumps(
                                            {
                                                "instance_id": record["instance_id"],
                                                "algorithm": algorithm,
                                                "budget": budget,
                                                "budget_mode": budget_mode,
                                                "run_index": run_index,
                                                "seed": seed_value,
                                                **point,
                                            },
                                            sort_keys=True,
                                            allow_nan=False,
                                        )
                                        + "\n"
                                    )
                                for point in record.get("convergence_timing", []):
                                    convergence_file.write(
                                        json.dumps(
                                            {
                                                "instance_id": record["instance_id"],
                                                "algorithm": algorithm,
                                                "budget": budget,
                                                "budget_mode": budget_mode,
                                                "run_index": run_index,
                                                "seed": seed_value,
                                                "trace_type": "timed_improvement",
                                                **point,
                                            },
                                            sort_keys=True,
                                            allow_nan=False,
                                        )
                                        + "\n"
                                    )
                            record_count += 1

        scalar_fields = [
            "record_schema_version", "status", "instance_id", "instance_sha256", "n_tasks", "n_edges",
            "graph_family", "communication_profile", "area_profile", "replicate",
            "algorithm", "algorithm_kind", "budget", "budget_mode", "budget_unit", "budget_value",
            "run_index", "seed", "run_order_index", "objective", "execution_cost", "communication_cost",
            "hardware_area", "hardware_area_limit", "feasible", "evaluations_used",
            "canonical_validation_calls", "budget_utilization", "feasible_evaluations",
            "candidate_feasibility_rate", "runtime_seconds", "cpu_time_seconds",
            "cpu_time_budget_seconds", "cpu_time_utilization", "cpu_time_overshoot_seconds",
            "wall_time_seconds", "wall_time_budget_seconds", "wall_time_utilization",
            "wall_time_overshoot_seconds", "primary_time_clock", "primary_time_seconds",
            "primary_time_budget_seconds", "primary_time_utilization", "primary_time_overshoot_seconds",
            "initialization_fallback_used", "stop_reason",
            "time_to_1pct_cpu_seconds", "time_to_0_5pct_cpu_seconds", "time_to_0_1pct_cpu_seconds",
            "time_to_optimum_cpu_seconds", "time_to_1pct_wall_seconds", "time_to_0_5pct_wall_seconds",
            "time_to_0_1pct_wall_seconds", "time_to_optimum_wall_seconds", "reference_objective",
            "optimality_gap_percent", "reached_proven_optimum", "assignment_bits", "error_type", "error_message",
        ]
        _write_csv(csv_path, run_records, scalar_fields)

        instance_keys = ("instance_id", "algorithm", "budget_mode", "budget")
        category_keys = (
            "algorithm", "budget_mode", "budget", "graph_family", "n_tasks",
            "communication_profile", "area_profile",
        )
        instance_summaries = _group_records(run_records, instance_keys)
        category_summaries = _group_records(run_records, category_keys)
        if instance_summaries:
            _write_csv(
                output_dir / "summary_by_instance.csv", instance_summaries, list(instance_summaries[0])
            )
        if category_summaries:
            _write_csv(
                output_dir / "summary_by_category.csv", category_summaries, list(category_summaries[0])
            )

        metadata.update(
            {
                "status": "completed",
                "completed_utc": datetime.now(timezone.utc).isoformat(),
                "n_run_records": record_count,
                "n_failed_runs": failure_count,
                "outputs": [
                    "run_results.jsonl", "run_results.csv", "convergence.jsonl",
                    "summary_by_instance.csv", "summary_by_category.csv",
                ],
            }
        )
        _write_json(output_dir / "experiment_metadata.json", metadata)
    except Exception as error:
        metadata.update(
            {
                "status": "failed",
                "failed_utc": datetime.now(timezone.utc).isoformat(),
                "n_run_records_written": record_count,
                "n_failed_runs": failure_count,
                "fatal_error_type": type(error).__name__,
                "fatal_error_message": str(error),
            }
        )
        _write_json(output_dir / "experiment_metadata.json", metadata)
        raise

    return {
        "status": "completed",
        "output_dir": str(output_dir.resolve()),
        "n_instances": len(selected),
        "n_run_records": record_count,
        "n_failed_runs": failure_count,
        "algorithms": list(algorithms),
        "budgets": list(selected_budgets),
        "budget_mode": budget_mode,
    }

