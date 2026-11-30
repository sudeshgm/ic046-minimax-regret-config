"""Replay sampler from the stored runtime matrix ([CLOSED-A], 'One run').

Instance streams: for seed s and candidate i, draws come from
numpy.random.default_rng([s, i]); the n-th run of candidate i uses the n-th draw
in every arm (common random numbers across arms for a given seed).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

STORED_UNSOLVED = 10000.0
T_MAX = 5000.0


def capped_sample(runtime: float, k: float) -> tuple[float, bool]:
    """Return (y, finished). finished iff runtime <= k and runtime != 10000;
    y = runtime if finished else k."""
    if not 0 < k <= T_MAX:
        raise ValueError("captime must lie in (0, 5000]")
    finished = bool(runtime <= k and runtime != STORED_UNSOLVED)
    return (float(runtime) if finished else float(k)), finished


class InstanceStreams:
    """Per-candidate i.i.d. uniform instance draws, extended lazily in blocks."""

    def __init__(self, n_instances: int, n_candidates: int, seed: int, block: int = 256):
        self.n_instances = n_instances
        self.block = block
        self._rngs = [np.random.default_rng([seed, i]) for i in range(n_candidates)]
        self._buf = [np.empty(0, dtype=np.int64) for _ in range(n_candidates)]

    def get(self, i: int, n: int) -> int:
        """Instance index of the n-th (0-based) run of candidate i."""
        while n >= self._buf[i].size:
            more = self._rngs[i].integers(0, self.n_instances, size=self.block)
            self._buf[i] = np.concatenate([self._buf[i], more])
        return int(self._buf[i][n])


BUDGET_UNITS = ("cpu_seconds", "runs")


@dataclass
class ReplaySampler:
    """Replay sampler with a budget in capped CPU-seconds (primary) or in runs.

    A run's cost is its capped sample y (finished: stored runtime; censored: k).
    Before each run the arm asks `exhausted()`; a run is started iff the consumed
    amount is below the budget, so the last run may take the total slightly over B.

    Checkpoints (optional, ascending, all <= budget, same unit): when `exhausted()`
    is called with consumed >= a checkpoint c < budget, `on_checkpoint(c)` is
    called and sampling continues. Because the arm calls `exhausted()` exactly where
    it would stop under budget c, the state seen by `on_checkpoint(c)` is the state
    in which an independent run with budget c would stop.
    """

    runtimes: np.ndarray            # (n_instances, n_candidates) train matrix
    seed: int
    budget: float                   # cap on consumed CPU-seconds or runs
    budget_unit: str = "cpu_seconds"
    checkpoints: tuple = ()
    on_checkpoint: object = None    # callable(checkpoint) or None
    n_runs: int = 0
    cpu_seconds: float = 0.0
    counts: np.ndarray = field(init=False)

    def __post_init__(self):
        if self.budget_unit not in BUDGET_UNITS:
            raise ValueError(f"budget_unit must be one of {BUDGET_UNITS}")
        self.runtimes = np.asarray(self.runtimes, float)
        n_inst, n_cand = self.runtimes.shape
        self.streams = InstanceStreams(n_inst, n_cand, self.seed)
        self.counts = np.zeros(n_cand, dtype=np.int64)
        cps = sorted(float(c) for c in self.checkpoints)
        if any(c > self.budget for c in cps):
            raise ValueError("checkpoints must not exceed the budget")
        self._pending = [c for c in cps if c < self.budget]

    @property
    def n_candidates(self) -> int:
        return self.runtimes.shape[1]

    def consumed(self) -> float:
        return self.cpu_seconds if self.budget_unit == "cpu_seconds" else float(self.n_runs)

    def _over_budget(self) -> bool:
        return self.consumed() >= self.budget

    def exhausted(self) -> bool:
        """True iff no further run may be started under the final budget.
        Fires pending checkpoints that the consumed amount has reached."""
        c = self.consumed()
        while self._pending and c >= self._pending[0]:
            cp = self._pending.pop(0)
            if self.on_checkpoint is not None:
                self.on_checkpoint(cp)
        return c >= self.budget

    def run(self, i: int, k: float) -> tuple[float, bool]:
        if self._over_budget():
            raise RuntimeError("budget exhausted")
        x = self.streams.get(i, int(self.counts[i]))
        y, fin = capped_sample(self.runtimes[x, i], k)
        self.counts[i] += 1
        self.n_runs += 1
        self.cpu_seconds += y
        return y, fin
