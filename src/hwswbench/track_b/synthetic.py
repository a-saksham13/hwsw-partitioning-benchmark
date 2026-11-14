"""Seeded synthetic benchmark generator for the separate Track B problem."""

from __future__ import annotations

from hashlib import sha256
import json
import math
from pathlib import Path
import random
from typing import Any

from .io import save_track_b_problem_json
from .model import TrackBEdge, TrackBProblem, TrackBTask

SUITE_ID = "hwsw-track-b-synthetic-v1"
GENERATOR_VERSION = "track-b-synthetic-generator-v1.0"
GRAPH_FAMILIES = ("chain", "fork_join", "layered", "sparse_random")
COMMUNICATION_PROFILES = {"low": 0.5, "high": 2.0}
AREA_PROFILES = {"tight": 0.35, "moderate": 0.60}
DEFAULT_SIZES = (6, 12, 20)
DEFAULT_REPLICATES = 5


def _stable_seed(master_seed: int, *parts: object) -> int:
    token = "|".join((str(master_seed), *(str(part) for part in parts)))
    return int.from_bytes(sha256(token.encode("utf-8")).digest()[:8], "big")


def _split_layers(n_tasks: int, n_layers: int) -> list[list[int]]:
    n_layers = min(n_layers, n_tasks)
    quotient, remainder = divmod(n_tasks, n_layers)
    layers: list[list[int]] = []
    cursor = 0
    for idx in range(n_layers):
        width = quotient + (1 if idx < remainder else 0)
        layers.append(list(range(cursor, cursor + width)))
        cursor += width
    return layers


def _topology(n_tasks: int, family: str, rng: random.Random) -> list[tuple[int, int]]:
    if n_tasks < 2:
        raise ValueError("Track B graph instances require at least two tasks")
    edges: set[tuple[int, int]] = set()
    if family == "chain":
        edges.update((idx, idx + 1) for idx in range(n_tasks - 1))
    elif family == "fork_join":
        if n_tasks < 3:
            raise ValueError("fork_join requires at least three tasks")
        edges.update((0, idx) for idx in range(1, n_tasks - 1))
        edges.update((idx, n_tasks - 1) for idx in range(1, n_tasks - 1))
    elif family == "layered":
        layers = _split_layers(n_tasks, 4 if n_tasks >= 4 else 2)
        for left, right in zip(layers, layers[1:]):
            for idx, src in enumerate(left):
                edges.add((src, right[idx % len(right)]))
            for idx, dst in enumerate(right):
                edges.add((left[idx % len(left)], dst))
            for src in left:
                for dst in right:
                    if rng.random() < 0.25:
                        edges.add((src, dst))
    elif family == "sparse_random":
        probability = min(0.45, 2.4 / max(n_tasks - 1, 1))
        for src in range(n_tasks):
            for dst in range(src + 1, n_tasks):
                if rng.random() < probability:
                    edges.add((src, dst))
        if not edges:
            edges.add((0, n_tasks - 1))
    else:
        raise ValueError(f"unknown graph_family: {family!r}")
    return sorted(edges)


def generate_track_b_instance(
    *,
    n_tasks: int,
    graph_family: str,
    communication_profile: str,
    area_profile: str,
    seed: int,
    instance_id: str | None = None,
) -> tuple[TrackBProblem, dict[str, Any]]:
    """Generate one deterministic Track B instance.

    The same ``seed`` and graph family produce identical task attributes and
    edge topology across communication/area profiles. Profiles change only
    transfer-time scale and FPGA area capacity respectively.
    """
    if n_tasks < 2:
        raise ValueError("n_tasks must be at least 2")
    if graph_family not in GRAPH_FAMILIES:
        raise ValueError(f"graph_family must be one of {GRAPH_FAMILIES}")
    if communication_profile not in COMMUNICATION_PROFILES:
        raise ValueError(f"communication_profile must be one of {tuple(COMMUNICATION_PROFILES)}")
    if area_profile not in AREA_PROFILES:
        raise ValueError(f"area_profile must be one of {tuple(AREA_PROFILES)}")

    # Deliberately separate random streams for task attributes, topology and
    # edge transfer weights, so paired profiles preserve the same skeleton.
    tasks_rng = random.Random(_stable_seed(seed, graph_family, n_tasks, "tasks"))
    graph_rng = random.Random(_stable_seed(seed, graph_family, n_tasks, "graph"))
    edge_rng = random.Random(_stable_seed(seed, graph_family, n_tasks, "edgeweights"))

    tasks: list[TrackBTask] = []
    for idx in range(n_tasks):
        cpu_time = float(tasks_rng.randint(12, 48))
        speedup = tasks_rng.uniform(1.15, 3.2)
        fpga_time = round(cpu_time / speedup, 4)
        fpga_area = float(tasks_rng.randint(1, 4))
        tasks.append(
            TrackBTask(
                task_id=f"b{idx:04d}",
                cpu_time=cpu_time,
                fpga_time=fpga_time,
                fpga_area=fpga_area,
            )
        )

    edge_pairs = _topology(n_tasks, graph_family, graph_rng)
    transfer_scale = COMMUNICATION_PROFILES[communication_profile]
    edges = tuple(
        TrackBEdge(
            src=f"b{src:04d}",
            dst=f"b{dst:04d}",
            transfer_time=round(edge_rng.uniform(0.8, 3.5) * transfer_scale, 4),
        )
        for src, dst in edge_pairs
    )

    total_area = sum(task.fpga_area for task in tasks)
    max_task_area = max(task.fpga_area for task in tasks)
    tight_capacity = min(total_area - 1, max(max_task_area, math.ceil(total_area * AREA_PROFILES["tight"])))
    if area_profile == "tight":
        capacity = float(tight_capacity)
    else:
        capacity = float(min(total_area - 1, max(tight_capacity + 1, math.ceil(total_area * AREA_PROFILES["moderate"]))))

    identifier = instance_id or (
        f"trackb_{graph_family}_n{n_tasks}_comm-{communication_profile}_"
        f"area-{area_profile}_s{seed}"
    )
    problem = TrackBProblem(
        name=identifier,
        tasks=tuple(tasks),
        edges=edges,
        fpga_area_capacity=capacity,
    )
    depth = _dag_depth(problem)
    metadata = {
        "track": "B",
        "suite_id": SUITE_ID,
        "generator_version": GENERATOR_VERSION,
        "master_seed": seed,
        "graph_family": graph_family,
        "n_tasks": n_tasks,
        "n_edges": len(edges),
        "graph_depth": depth,
        "communication_profile": communication_profile,
        "communication_scale": transfer_scale,
        "area_profile": area_profile,
        "fpga_area_capacity": capacity,
        "total_task_fpga_area": total_area,
    }
    return problem, metadata


def _dag_depth(problem: TrackBProblem) -> int:
    predecessors = problem.predecessors
    remaining = {task_id: len(edges) for task_id, edges in predecessors.items()}
    depth = {task_id: 1 for task_id in problem.task_ids}
    ready = sorted(task_id for task_id, degree in remaining.items() if degree == 0)
    successors = problem.successors
    while ready:
        task_id = ready.pop(0)
        for edge in successors[task_id]:
            depth[edge.dst] = max(depth[edge.dst], depth[task_id] + 1)
            remaining[edge.dst] -= 1
            if remaining[edge.dst] == 0:
                ready.append(edge.dst)
                ready.sort()
    return max(depth.values())


def build_track_b_suite(
    output_dir: str | Path,
    *,
    master_seed: int = 20261113,
    sizes: tuple[int, ...] = DEFAULT_SIZES,
    replicates: int = DEFAULT_REPLICATES,
    families: tuple[str, ...] = GRAPH_FAMILIES,
) -> dict[str, Any]:
    """Build a frozen, paired Track B factorial suite and SHA-256 manifest."""
    if replicates < 1:
        raise ValueError("replicates must be at least 1")
    if not sizes or any(size < 2 for size in sizes):
        raise ValueError("sizes must contain task counts >= 2")
    if len(set(sizes)) != len(sizes):
        raise ValueError("sizes must be unique")
    if not families or any(family not in GRAPH_FAMILIES for family in families):
        raise ValueError(f"families must be selected from {GRAPH_FAMILIES}")

    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    entries: list[dict[str, Any]] = []
    for family in families:
        for size in sizes:
            for replicate in range(replicates):
                skeleton_seed = _stable_seed(master_seed, family, size, replicate)
                skeleton_id = f"{family}_n{size}_r{replicate:02d}"
                for comm_profile in COMMUNICATION_PROFILES:
                    for area_profile in AREA_PROFILES:
                        instance_id = (
                            f"trackb_{family}_n{size}_comm-{comm_profile}_"
                            f"area-{area_profile}_r{replicate:02d}"
                        )
                        problem, metadata = generate_track_b_instance(
                            n_tasks=size,
                            graph_family=family,
                            communication_profile=comm_profile,
                            area_profile=area_profile,
                            seed=skeleton_seed,
                            instance_id=instance_id,
                        )
                        relative_path = Path("instances") / f"{instance_id}.json"
                        instance_path = root / relative_path
                        save_track_b_problem_json(problem, instance_path, metadata)
                        digest = sha256(instance_path.read_bytes()).hexdigest()
                        entries.append(
                            {
                                "instance_id": instance_id,
                                "path": relative_path.as_posix(),
                                "sha256": digest,
                                "n_tasks": size,
                                "graph_family": family,
                                "skeleton_id": skeleton_id,
                                "replicate": replicate,
                                "communication_profile": comm_profile,
                                "area_profile": area_profile,
                                "n_edges": len(problem.edges),
                            }
                        )

    design = {
        "graph_families": list(families),
        "task_sizes": list(sizes),
        "communication_profiles": list(COMMUNICATION_PROFILES),
        "fpga_area_profiles": list(AREA_PROFILES),
        "replicates_per_family_size": replicates,
        "n_skeletons": len(families) * len(sizes) * replicates,
        "n_instances": len(entries),
        "paired_factors": ["communication_profile", "area_profile"],
    }
    manifest = {
        "suite_id": SUITE_ID,
        "generator_version": GENERATOR_VERSION,
        "model_version": "track-b-v1.0",
        "schema_version": 1,
        "master_seed": master_seed,
        "design": design,
        "instances": entries,
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    readme = (
        "# Track B synthetic benchmark suite\n\n"
        f"Suite: `{SUITE_ID}`\n\n"
        f"Instances: **{len(entries)}**. Graph skeletons: **{design['n_skeletons']}**.\n\n"
        "The JSON instances and `manifest.json` are the reproduction source of truth. "
        "Communication and area profiles are paired within each graph skeleton.\n"
    )
    (root / "README.md").write_text(readme, encoding="utf-8")
    return manifest
