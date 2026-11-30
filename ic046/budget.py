"""Budget grids ([CLOSED-F]).

Primary unit: capped CPU-seconds. mu = mean of y at captime 5000 s over all
train cells (stored 10000 counts as 5000, i.e. y = min(runtime, 5000)); this is a
data description of the train matrix, not a result of the claim.
CPU-seconds grid = mu * 42 * {10, 20, 40, 80, 160, 320}; primary B = mu * 3360.
The run-count grid 42 * {10, ..., 320} is kept as an exploratory equal-runs report.
"""
from __future__ import annotations

import numpy as np

STORED_UNSOLVED = 10000.0
T_MAX = 5000.0
N_CANDIDATES = 42
RUNS_PER_CANDIDATE = (10, 20, 40, 80, 160, 320)
PRIMARY_RUNS = 3360
RUN_GRID = tuple(N_CANDIDATES * r for r in RUNS_PER_CANDIDATE)   # exploratory only


def mean_capped_runtime(train: np.ndarray) -> float:
    """mu: mean over train cells of y at k = 5000 s (stored 10000 -> 5000)."""
    t = np.asarray(train, float)
    y = np.where(t == STORED_UNSOLVED, T_MAX, np.minimum(t, T_MAX))
    return float(y.mean())


def cpu_grid(mu: float) -> tuple[float, ...]:
    return tuple(mu * r for r in RUN_GRID)


def primary_cpu_budget(mu: float) -> float:
    return mu * PRIMARY_RUNS
