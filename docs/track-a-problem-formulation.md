# Benchmark Track A — Problem Formulation (v0.1)

## Scope

Track A studies static assignment of application tasks to one software platform or one hardware accelerator. The application is a DAG. Each task has two implementation costs and a hardware-area cost. Each dependency has one symmetric penalty if its endpoints are placed on different platforms.

## Variables

For every task `i`:

- `x_i = 0`: software;
- `x_i = 1`: hardware.

For every dependency `(i,j)`:

- `y_ij = 1` when `x_i != x_j`;
- `y_ij = 0` otherwise.

## Optimization problem

$$
\begin{aligned}
\min_{x,y}\quad &
\sum_{i\in V}\big((1-x_i)t_i^{SW}+x_i t_i^{HW}\big)
+\sum_{(i,j)\in E}c_{ij}y_{ij}\\
\text{s.t.}\quad & y_{ij}\ge x_i-x_j &&\forall(i,j)\in E\\
& y_{ij}\ge x_j-x_i &&\forall(i,j)\in E\\
& y_{ij}\le x_i+x_j &&\forall(i,j)\in E\\
& y_{ij}\le 2-x_i-x_j &&\forall(i,j)\in E\\
& \sum_{i\in V}a_i x_i\le A_{max}\\
& x_i\in\{0,1\},\quad y_{ij}\in\{0,1\}.
\end{aligned}
$$

The four inequalities enforce `y_ij = |x_i-x_j|` exactly.

## Why this formulation first?

- It has a clear, independently checkable objective.
- Every algorithm can call one shared evaluator.
- Small instances can be solved exactly by enumeration or an ILP solver.
- Graph structure and hardware-area tightness can be varied independently.
- It is simple enough to support unit tests and hand-calculated examples.

## Limitations and future tracks

The objective is additive; the DAG is currently used to represent dependencies and communication-boundary costs, not to compute a schedule or makespan. The model assumes one symmetric communication penalty per crossing edge. Future tracks may introduce asymmetric transfers, shared-link contention, processor availability, scheduling, energy, memory and multiple accelerators. Such changes must receive a new track/model version so results from different formulations are never conflated.
