# Track B v1.0: scheduling-aware HW/SW partitioning

## 1. Purpose and separation from Track A

Track B models the interaction between implementation choice and execution order. It is a distinct optimization problem from Track A.

- **Track A** chooses a software/hardware implementation for each task and minimizes an additive execution-plus-cut-communication cost under a total hardware-area limit.
- **Track B** chooses a CPU/FPGA implementation *and* a start time for each task, and minimizes the end-to-end makespan under precedence and concurrent-resource constraints.

Track A's evaluator, objective values, instances and historical results are not changed by Track B.

## 2. Architecture fixed for Track B v1.0

The target platform contains:

1. **One CPU core.** It executes at most one software task at a time. CPU tasks are non-preemptive.
2. **One FPGA fabric.** Multiple hardware tasks may execute concurrently when their combined area demand does not exceed the FPGA's area capacity. FPGA tasks are non-preemptive and cannot be partially reconfigured while executing.
3. **A logical CPU/FPGA data-transfer interface.** A dependency crossing between CPU and FPGA incurs a fixed transfer delay. In v1.0, this delay is represented as a precedence lag; the interface is not a separately capacity-constrained resource, and transfer operations do not contend with one another.

The architecture executes CPU and FPGA tasks concurrently. Every task is statically assigned to exactly one domain for the entire application run. There is no task migration, replication, preemption, dynamic FPGA reconfiguration, or energy model.

## 3. Application model

An application is a directed acyclic graph (DAG):

$$
G=(V,E)
$$

Each task \(i\in V\) has:

- CPU execution time \(p_i^C>0\),
- FPGA execution time \(p_i^F>0\),
- FPGA area demand \(a_i>0\).

Each dependency \((i,j)\in E\) has a non-negative cross-domain transfer delay \(d_{ij}\geq0\).

The FPGA has a fixed area capacity \(A_F\), and every single task must fit individually: \(a_i\leq A_F\).

Time values are deterministic and use a common arbitrary time unit within an instance. Area values use a common abstract area unit within an instance. The benchmark does not claim physical calibration to a particular CPU, FPGA family, clock rate, or synthesis flow.

## 4. Decision variables

For every task \(i\):

- \(x_i\in\{0,1\}\): 0 assigns the task to the CPU; 1 assigns it to the FPGA.
- \(s_i\geq0\): task start time.
- \(f_i\): task finish time.

Selected execution time is:

$$
p_i(x_i)=(1-x_i)p_i^C+x_ip_i^F
$$

and:

$$
f_i=s_i+p_i(x_i).
$$

## 5. Constraints

### 5.1 Precedence and communication

Every DAG edge must satisfy:

$$
s_j\geq f_i+d_{ij}|x_i-x_j|,\qquad (i,j)\in E.
$$

Thus, dependencies within the same execution domain have zero additional transfer lag, while CPU-to-FPGA and FPGA-to-CPU dependencies incur the edge's fixed transfer delay.

### 5.2 CPU capacity

For every pair of CPU-assigned tasks, their execution intervals must not overlap:

$$
[s_i,f_i)\cap[s_j,f_j)=\emptyset
\quad\text{when }x_i=x_j=0, i\ne j.
$$

This represents one non-preemptive CPU core.

### 5.3 FPGA area capacity

At every time \(t\), the sum of the area requirements of concurrently executing FPGA tasks must fit:

$$
\sum_{i:x_i=1,\,s_i\leq t<f_i}a_i\leq A_F.
$$

The half-open interval convention means a task finishing at time \(t\) releases its area before another task starting at \(t\) consumes area.

## 6. Objective

Minimize application completion time:

$$
\boxed{\min C_{\max}=\min\max_{i\in V}f_i.}
$$

This is end-to-end makespan. It is not the sum of task durations, not Track A's additive objective, and not a CPU-time or wall-time budget for the optimizer itself.

## 7. Canonical evaluator

`hwswbench.track_b.evaluate_schedule` accepts an explicit mode/start-time schedule and checks:

- every task appears exactly once;
- all task modes and start times are valid;
- every precedence edge and cross-domain transfer lag is satisfied;
- no CPU intervals overlap;
- concurrent FPGA area never exceeds capacity.

It reports feasibility, makespan, CPU busy time, FPGA area-time, total cross-domain edge-lag sum, task start/finish times and explicit violations. Track B experiment algorithms must be judged by this evaluator, not by their own internal objective calculations.

The cross-domain delay total is a sum of edge lags, **not** measured link occupancy or a resource-constrained communication schedule.

## 8. Exact small-instance references

For fixed task modes, the solver enumerates every precedence-feasible topological priority list and decodes each with a serial schedule generation scheme (SSGS). It also enumerates every binary CPU/FPGA mode assignment. Each task is placed at its earliest start time that respects its already placed predecessors and the already placed resource intervals.

The reference solver reports an optimum only if enumeration completes. A configurable schedule-count safety limit raises an error rather than writing an unproven incumbent as exact.

The exact search is intended for small instances (default suite reference size: six tasks). Its scope is exactness within Track B v1.0's non-preemptive CPU, cumulative FPGA-area, precedence-lag model. This exhaustive method is not intended for the 12- or 20-task suite sizes.

The use of serial schedule generation and active-schedule enumeration follows established multi-mode resource-constrained project-scheduling methods; see Sprecher and Drexl (1998) and the schedule-generation discussion cited below.

## 9. Explicit exclusions / limitations

Track B v1.0 does not model:

- contention or capacity on the transfer interface;
- transfer start times, DMA engines, bus arbitration, or communication overlap rules;
- multiple CPU cores, multiple FPGAs, heterogeneous FPGA regions, or partial reconfiguration;
- task preemption, migration, replication, or streaming/pipelined execution;
- release times, deadlines, periodic workloads, stochastic execution times, energy, power, or thermal constraints;
- detailed cache, memory-bandwidth, synchronization, or operating-system overhead.

These are candidates for later model extensions. They must not be implicitly assumed in results from v1.0.

## 10. References

1. A. Sprecher and A. Drexl, “Multi-mode resource-constrained project scheduling by a simple, general and powerful sequencing algorithm,” *European Journal of Operational Research*, vol. 107, no. 2, pp. 431–450, 1998. https://doi.org/10.1016/S0377-2217(97)00348-2
2. Z. Miao, C. Shao, H. Li and Z. Tang, “Review of Task-Scheduling Methods for Heterogeneous Chips,” *Electronics*, vol. 14, no. 6, 1191, 2025. https://doi.org/10.3390/electronics14061191
3. “Task Mapping and Scheduling in FPGA-based Heterogeneous Real-time Systems: A RISC-V Case-Study,” IEEE DSD, 2022. https://doi.org/10.1109/DSD57027.2022.00027
