"""Minimal Track B schedule evaluation and exact-reference example."""

from hwswbench.track_b import (
    CPU,
    FPGA,
    TrackBEdge,
    TrackBProblem,
    TrackBSchedule,
    TrackBScheduleEntry,
    TrackBTask,
    evaluate_schedule,
    exact_track_b_reference,
)

problem = TrackBProblem(
    name="quickstart_track_b",
    tasks=(
        TrackBTask("decode", cpu_time=12.0, fpga_time=5.0, fpga_area=2.0),
        TrackBTask("transform", cpu_time=18.0, fpga_time=7.0, fpga_area=3.0),
        TrackBTask("encode", cpu_time=10.0, fpga_time=4.0, fpga_area=2.0),
    ),
    edges=(
        TrackBEdge("decode", "encode", transfer_time=2.0),
        TrackBEdge("transform", "encode", transfer_time=1.5),
    ),
    fpga_area_capacity=3.0,
)

schedule = TrackBSchedule(
    instance_id=problem.name,
    entries=(
        TrackBScheduleEntry("decode", FPGA, start=0.0),
        TrackBScheduleEntry("transform", CPU, start=0.0),
        # decode finishes at 5; its FPGA->CPU/CPU->FPGA boundary lag is 2.
        # transform finishes at 18 on CPU; the CPU->FPGA edge adds 1.5.
        TrackBScheduleEntry("encode", FPGA, start=19.5),
    ),
)

evaluation = evaluate_schedule(problem, schedule)
print("Feasible:", evaluation.feasible)
print("Makespan:", evaluation.makespan)
print("Violations:", evaluation.violations)

exact = exact_track_b_reference(problem, max_tasks=6)
print("Exact makespan:", exact.makespan)
print("Optimality proven:", exact.optimality_proven)
