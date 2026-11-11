"""Controlled, seeded benchmark-suite generation for Track A.

The suite varies graph topology, communication intensity, and hardware-area
capacity as separate experimental factors.  For paired comparisons, all
instances that share (family, task count, replicate) use identical task costs
and identical edge topology; only the explicitly named factor changes.
"""

from __future__ import annotations

from hashlib import sha256
import json
import math
from pathlib import Path
import random
from typing import Any, Iterable

from .io import MODEL_VERSION, save_problem_json
from .model import Edge, PartitioningProblem, Task

SUITE_ID = "hwsw-partitioning-core-v1"
GENERATOR_VERSION = "core-suite-generator-v1"

GRAPH_FAMILIES = ("chain", "fork_join", "layered", "sparse_random", "dense_random")
COMMUNICATION_PROFILES = {
    # rho = expected boundary penalty at a hypothetical 50% edge cut /
    # aggregate positive SW->HW task-cost savings.
    "compute_dominant": 0.10,
    "balanced": 0.50,
    "communication_dominant": 1.50,
}
AREA_PROFILES = {
    "tight": 0.25,
    "moderate": 0.50,
    "loose": 0.75,
}
DEFAULT_SIZES = (12, 40, 100)
DEFAULT_REPLICATES = 2


def _stable_seed(master_seed: int, *parts: object) -> int:
    """Derive a stable 32-bit seed without relying on Python's salted hash()."""
    payload = "|".join([str(master_seed), *(str(part) for part in parts)])
    return int.from_bytes(sha256(payload.encode("utf-8")).digest()[:4], "big")


def _partition_layers(n_tasks: int, n_layers: int) -> list[list[int]]:
    """Split topologically ordered task indices into near-equal layers."""
    q, r = divmod(n_tasks, n_layers)
    layers: list[list[int]] = []
    start = 0
    for layer_index in range(n_layers):
        width = q + (1 if layer_index < r else 0)
        layers.append(list(range(start, start + width)))
        start += width
    return layers


def _generate_topology(
    n_tasks: int,
    family: str,
    rng: random.Random,
) -> list[tuple[int, int]]:
    """Return directed edges as index pairs; every edge points forward."""
    edges: set[tuple[int, int]] = set()

    if family == "chain":
        edges.update((i, i + 1) for i in range(n_tasks - 1))

    elif family == "fork_join":
        if n_tasks < 3:
            raise ValueError("fork_join requires at least 3 tasks")
        source, sink = 0, n_tasks - 1
        for middle in range(1, n_tasks - 1):
            edges.add((source, middle))
            edges.add((middle, sink))

    elif family == "layered":
        n_layers = min(8, max(2, round(math.sqrt(n_tasks))))
        layers = _partition_layers(n_tasks, n_layers)
        for layer_idx in range(len(layers) - 1):
            left, right = layers[layer_idx], layers[layer_idx + 1]
            # Guarantee at least one outgoing edge per source and one incoming
            # edge per destination between adjacent layers.
            for pos, src in enumerate(left):
                edges.add((src, right[pos % len(right)]))
            for pos, dst in enumerate(right):
                edges.add((left[pos % len(left)], dst))
            # Add controlled extra connectivity without skip-layer edges.
            for src in left:
                for dst in right:
                    if rng.random() < 0.18:
                        edges.add((src, dst))

    elif family in {"sparse_random", "dense_random"}:
        # Expected undirected average degree is approximately 4 in the sparse
        # family. Dense graphs use a fixed probability over forward pairs.
        probability = min(1.0, 4.0 / max(n_tasks - 1, 1)) if family == "sparse_random" else 0.28
        for src in range(n_tasks):
            for dst in range(src + 1, n_tasks):
                if rng.random() < probability:
                    edges.add((src, dst))
        # Keep random instances non-empty, including small edge cases.
        if not edges and n_tasks > 1:
            edges.add((0, n_tasks - 1))

    else:
        raise ValueError(f"unknown graph family: {family!r}")

    return sorted(edges)


def _graph_metrics(n_tasks: int, edge_pairs: list[tuple[int, int]]) -> dict[str, Any]:
    successors: list[list[int]] = [[] for _ in range(n_tasks)]
    indegree = [0] * n_tasks
    for src, dst in edge_pairs:
        successors[src].append(dst)
        indegree[dst] += 1

    # Node indices are topological, so one forward pass gives the longest path.
    longest_path = [1] * n_tasks
    for src in range(n_tasks):
        for dst in successors[src]:
            longest_path[dst] = max(longest_path[dst], longest_path[src] + 1)

    n_edges = len(edge_pairs)
    possible_edges = n_tasks * (n_tasks - 1) / 2
    return {
        "n_tasks": n_tasks,
        "n_edges": n_edges,
        "dag_density": n_edges / possible_edges if possible_edges else 0.0,
        "average_undirected_degree": 2.0 * n_edges / n_tasks,
        "n_sources": sum(value == 0 for value in indegree),
        "n_sinks": sum(not values for values in successors),
        "critical_path_nodes": max(longest_path),
    }


def generate_benchmark_instance(
    *,
    n_tasks: int,
    graph_family: str,
    communication_profile: str,
    area_profile: str,
    seed: int,
    name: str | None = None,
) -> tuple[PartitioningProblem, dict[str, Any]]:
    """Generate one controlled Track A instance and its provenance metadata.

    Paired-instance rule:
      For fixed ``(n_tasks, graph_family, seed)``, task attributes and edge
      endpoints are identical across communication and area profiles. The
      communication profile changes only edge weights; the area profile
      changes only the area limit.
    """
    if n_tasks < 3:
        raise ValueError("n_tasks must be at least 3 for the core benchmark suite")
    if graph_family not in GRAPH_FAMILIES:
        raise ValueError(f"graph_family must be one of {GRAPH_FAMILIES}")
    if communication_profile not in COMMUNICATION_PROFILES:
        raise ValueError(f"communication_profile must be one of {tuple(COMMUNICATION_PROFILES)}")
    if area_profile not in AREA_PROFILES:
        raise ValueError(f"area_profile must be one of {tuple(AREA_PROFILES)}")

    task_rng = random.Random(_stable_seed(seed, "task-costs"))
    topology_rng = random.Random(_stable_seed(seed, "topology"))
    comm_rng = random.Random(_stable_seed(seed, "communication-weights", communication_profile))

    tasks: list[Task] = []
    for index in range(n_tasks):
        sw_time = task_rng.uniform(80.0, 120.0)
        # A heterogeneous mix: most tasks benefit from HW acceleration, while
        # a minority are poor HW candidates. This avoids trivial all-HW cases.
        if task_rng.random() < 0.75:
            speedup = task_rng.uniform(1.25, 3.50)
        else:
            speedup = task_rng.uniform(0.55, 0.95)
        hw_time = sw_time / speedup
        hw_area = task_rng.uniform(8.0, 24.0)
        tasks.append(
            Task(
                task_id=f"t{index:04d}",
                sw_time=sw_time,
                hw_time=hw_time,
                hw_area=hw_area,
            )
        )

    edge_pairs = _generate_topology(n_tasks, graph_family, topology_rng)
    positive_hw_savings = sum(max(task.sw_time - task.hw_time, 0.0) for task in tasks)
    rho = COMMUNICATION_PROFILES[communication_profile]

    raw_weights = [comm_rng.uniform(0.85, 1.15) for _ in edge_pairs]
    raw_weight_sum = sum(raw_weights)
    # Normalize so that a hypothetical 50% cut incurs rho times the aggregate
    # positive per-task SW->HW savings. This gives the profile a scale that is
    # comparable across graph sizes and densities.
    target_total_edge_cost = 2.0 * rho * positive_hw_savings
    scaled_weights = [target_total_edge_cost * weight / raw_weight_sum for weight in raw_weights]

    edges = tuple(
        Edge(src=f"t{src:04d}", dst=f"t{dst:04d}", comm_cost=cost)
        for (src, dst), cost in zip(edge_pairs, scaled_weights)
    )

    total_hw_area = sum(task.hw_area for task in tasks)
    area_fraction = AREA_PROFILES[area_profile]
    area_limit = area_fraction * total_hw_area
    instance_name = name or (
        f"{graph_family}__n{n_tasks}__comm-{communication_profile}__"
        f"area-{area_profile}__seed-{seed}"
    )
    problem = PartitioningProblem(
        name=instance_name,
        tasks=tuple(tasks),
        edges=edges,
        hw_area_limit=area_limit,
    )

    graph = _graph_metrics(n_tasks, edge_pairs)
    actual_normalized_ratio = (
        0.5 * sum(edge.comm_cost for edge in edges) / positive_hw_savings
        if positive_hw_savings > 0
        else None
    )
    metadata: dict[str, Any] = {
        "suite_id": SUITE_ID,
        "generator_version": GENERATOR_VERSION,
        "model_version": MODEL_VERSION,
        "seed": seed,
        "factors": {
            "graph_family": graph_family,
            "communication_profile": communication_profile,
            "communication_ratio_target": rho,
            "area_profile": area_profile,
            "area_capacity_fraction": area_fraction,
        },
        "graph_metrics": graph,
        "cost_metrics": {
            "positive_sw_to_hw_savings": positive_hw_savings,
            "total_edge_communication_cost": sum(edge.comm_cost for edge in edges),
            "normalized_communication_ratio": actual_normalized_ratio,
            "mean_edge_communication_cost": sum(edge.comm_cost for edge in edges) / len(edges),
        },
        "resource_metrics": {
            "total_hardware_area": total_hw_area,
            "hardware_area_limit": area_limit,
        },
        "generation_notes": {
            "paired_instance_key": f"{graph_family}__n{n_tasks}__seed-{seed}",
            "task_costs_and_topology_shared_across_profiles": True,
            "communication_normalization": (
                "0.5 * sum(edge costs) / sum(positive SW-to-HW task savings)"
            ),
            "interpretation": (
                "communication ratio is a scaling reference under a hypothetical "
                "50 percent edge cut; it is not the realized cut cost of an optimizer"
            ),
        },
    }
    return problem, metadata


def _instance_id(
    graph_family: str,
    n_tasks: int,
    communication_profile: str,
    area_profile: str,
    replicate: int,
) -> str:
    return (
        f"{graph_family}__n{n_tasks:03d}__comm-{communication_profile}__"
        f"area-{area_profile}__r{replicate:02d}"
    )


def build_core_suite(
    output_dir: str | Path,
    *,
    master_seed: int = 20261027,
    sizes: Iterable[int] = DEFAULT_SIZES,
    replicates: int = DEFAULT_REPLICATES,
) -> dict[str, Any]:
    """Generate and freeze the complete factorial core suite.

    Default design: 5 graph families x 3 sizes x 3 communication profiles x
    3 area profiles x 2 replicates = 270 JSON instances.
    """
    size_values = tuple(sorted(set(int(value) for value in sizes)))
    if not size_values or any(value < 3 for value in size_values):
        raise ValueError("sizes must contain integers >= 3")
    if replicates < 1:
        raise ValueError("replicates must be >= 1")

    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    entries: list[dict[str, Any]] = []

    for family in GRAPH_FAMILIES:
        for n_tasks in size_values:
            for replicate in range(replicates):
                # The same seed is deliberately reused across cost and area
                # profiles to produce paired instances for controlled studies.
                instance_seed = _stable_seed(master_seed, family, n_tasks, replicate)
                for comm_profile in COMMUNICATION_PROFILES:
                    for area_profile in AREA_PROFILES:
                        instance_id = _instance_id(
                            family, n_tasks, comm_profile, area_profile, replicate
                        )
                        problem, metadata = generate_benchmark_instance(
                            n_tasks=n_tasks,
                            graph_family=family,
                            communication_profile=comm_profile,
                            area_profile=area_profile,
                            seed=instance_seed,
                            name=instance_id,
                        )
                        relative_path = Path("instances") / f"{instance_id}.json"
                        destination = root / relative_path
                        save_problem_json(problem, destination, metadata=metadata)
                        digest = sha256(destination.read_bytes()).hexdigest()
                        entries.append(
                            {
                                "instance_id": instance_id,
                                "path": relative_path.as_posix(),
                                "sha256": digest,
                                "n_tasks": problem.n_tasks,
                                "n_edges": len(problem.edges),
                                "graph_family": family,
                                "communication_profile": comm_profile,
                                "area_profile": area_profile,
                                "replicate": replicate,
                                "seed": instance_seed,
                                "exact_enumeration_recommended": problem.n_tasks <= 12,
                            }
                        )

    manifest: dict[str, Any] = {
        "suite_id": SUITE_ID,
        "suite_version": 1,
        "generator_version": GENERATOR_VERSION,
        "model_version": MODEL_VERSION,
        "master_seed": master_seed,
        "design": {
            "graph_families": list(GRAPH_FAMILIES),
            "sizes": list(size_values),
            "communication_profiles": COMMUNICATION_PROFILES,
            "area_profiles": AREA_PROFILES,
            "replicates": replicates,
            "n_instances": len(entries),
            "factorial_design": True,
            "pairing": (
                "Within each graph family, task count and replicate, task costs and "
                "topology are held constant across communication and area profiles."
            ),
        },
        "instances": entries,
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest
