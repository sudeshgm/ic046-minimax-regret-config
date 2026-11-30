"""Arms of PREREG_DRAFT.md section 5: B1, B2, B3, C1, C2, M.

All arms: delta = 0.05, [CLOSED-A] bounds, shared per-candidate instance streams,
ties broken by lowest index. Budget: capped CPU-seconds (primary, default) or runs
(exploratory / tests). A run is started iff the consumed amount is below the
budget; the last run may exceed it; an arm may stop early.

Checkpoints: optional ascending budgets below the final budget. The result's
`snapshots[c]` = (choice, n_runs, cpu_seconds) in the state where an independent
run with budget c would stop (see ReplaySampler).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import numpy as np

from .bounds import DELTA, BoundState
from .sampler import ReplaySampler
from .utilities import (
    Utility,
    captime_marginalised_utility,
    default_family,
    midpoint_utility,
)

T_MAX = 5000.0
CAPTIME_SCHEDULE = (100.0, 200.0, 400.0, 800.0, 1600.0, 3200.0, 5000.0)


@dataclass
class ArmResult:
    arm: str
    choice: int
    n_runs: int
    cpu_seconds: float
    epsilon: float | None = None              # certificate on max-over-U regret (M, and others for reference)
    trace: list[tuple[int, int, float]] = field(default_factory=list)   # (runs, i*, epsilon_t) for M
    snapshots: dict = field(default_factory=dict)   # checkpoint -> (choice, n_runs, cpu_seconds)


def _argmin(x: np.ndarray) -> int:
    return int(np.argmin(x))       # numpy returns the first (lowest index) on ties


def _argmax(x: np.ndarray) -> int:
    return int(np.argmax(x))


def _next_captime(k: float) -> float:
    for c in CAPTIME_SCHEDULE:
        if c > k:
            return c
    return T_MAX


class _Captimes:
    def __init__(self, n: int, initial: float = CAPTIME_SCHEDULE[0]):
        self.k = np.full(n, float(initial))

    def maybe_raise(self, st: BoundState, i: int, v: int) -> None:
        """Raise k_i if the censoring slack at utility index v exceeds rad(n_i)."""
        if self.k[i] < T_MAX and st.n[i] >= 1 and st.slack()[i, v] > st.radius()[i]:
            self.k[i] = _next_captime(self.k[i])


def _run(st: BoundState, sp: ReplaySampler, i: int, k: float) -> bool:
    if sp.exhausted():
        return False
    y, fin = sp.run(i, k)
    st.update(i, y, fin, k)
    return True


SAMPLE_TIEBREAKS = ("index", "nmin")
DEFAULT_SAMPLE_TIEBREAK = "nmin"   # fewest samples, then lowest index


def _mm_quantities(st: BoundState, sample_tiebreak: str = DEFAULT_SAMPLE_TIEBREAK):
    """istar, cstar, jstar, challenger s and its defining utility c_s ([CLOSED-A]).

    sample_tiebreak only affects who is sampled (jstar, s), never istar:
      "nmin" (default): remaining ties -> fewest samples st.n, then lowest index;
      "index" (earlier drafted alternative): remaining ties -> lowest index.
    For jstar, candidates j != istar are preferred among the tied max Ub in both rules.
    """
    if sample_tiebreak not in SAMPLE_TIEBREAKS:
        raise ValueError(f"sample_tiebreak must be one of {SAMPLE_TIEBREAKS}")
    MRhat = st.regret_hat().max(axis=1)
    Rup = st.regret_up()
    Rlo = st.regret_lo()
    Ub = st.upper()
    istar = _argmin(MRhat)
    cstar = _argmax(Rup[istar])
    col = Ub[:, cstar].copy()
    best = col.max()
    ties = np.flatnonzero(col == best)
    others = ties[ties != istar]
    pool = others if others.size else ties
    if sample_tiebreak == "index":
        jstar = int(pool[0])
    else:
        jstar = int(min(pool, key=lambda j: (int(st.n[j]), int(j))))
    c = Rup.argmax(axis=1)                     # c_i for every i
    lo_at_c = Rlo[np.arange(st.N), c].astype(float)
    lo_at_c[istar] = np.inf
    if st.N <= 1:
        s = istar
    elif sample_tiebreak == "index":
        s = _argmin(lo_at_c)
    else:
        s = int(min((i for i in range(st.N) if i != istar),
                    key=lambda i: (lo_at_c[i], int(st.n[i]), i)))
    return istar, int(cstar), jstar, s, int(c[s])


def epsilon_of(st: BoundState, i: int) -> float:
    return float(np.clip(st.regret_up()[i].max(), 0.0, 1.0))


def _new(runtimes, seed, budget, family, delta, m_union=None, budget_unit="cpu_seconds", checkpoints=()):
    fam = list(family or default_family())
    sp = ReplaySampler(runtimes, seed=seed, budget=budget, budget_unit=budget_unit,
                       checkpoints=tuple(checkpoints))
    st = BoundState(sp.n_candidates, fam, delta=delta, m_union=m_union)
    return fam, sp, st


def _attach(sp: ReplaySampler, snaps: dict, choice_fn) -> None:
    sp.on_checkpoint = lambda c: snaps.__setitem__(c, (int(choice_fn()), sp.n_runs, sp.cpu_seconds))


def _finish(res: "ArmResult", sp: ReplaySampler, snaps: dict, checkpoints) -> "ArmResult":
    """Checkpoints not fired because the arm stopped early get the final state;
    the final budget itself is recorded too."""
    for c in list(checkpoints) + [sp.budget]:
        snaps.setdefault(float(c), (res.choice, res.n_runs, res.cpu_seconds))
    res.snapshots = dict(sorted(snaps.items()))
    return res


# --------------------------------------------------------------------------- B1
def run_b1(runtimes, seed: int, budget: float, family: Sequence[Utility] | None = None, delta: float = DELTA,
           budget_unit: str = "cpu_seconds", checkpoints=()) -> ArmResult:
    _, sp, st = _new(runtimes, seed, budget, family, delta, budget_unit=budget_unit, checkpoints=checkpoints)
    snaps: dict = {}
    _attach(sp, snaps, lambda: _argmin(st.regret_hat().max(axis=1)))
    t = 0
    while not sp.exhausted():
        _run(st, sp, t % st.N, T_MAX)
        t += 1
    choice = _argmin(st.regret_hat().max(axis=1))
    return _finish(ArmResult("B1", choice, sp.n_runs, sp.cpu_seconds, epsilon_of(st, choice)), sp, snaps, checkpoints)


# --------------------------------------------------------------------------- B2
def run_b2(runtimes, seed: int, budget: float, family: Sequence[Utility] | None = None, delta: float = DELTA,
           budget_unit: str = "cpu_seconds", checkpoints=()) -> ArmResult:
    _, sp, st = _new(runtimes, seed, budget, family, delta, budget_unit=budget_unit, checkpoints=checkpoints)
    active = list(range(st.N))
    holder = {"active": active}

    def choose():
        MRhat = st.regret_hat().max(axis=1)
        return min(holder["active"], key=lambda i: (MRhat[i], i))

    snaps: dict = {}
    _attach(sp, snaps, choose)
    while len(active) > 1 and not sp.exhausted():
        complete = True
        for i in active:
            if not _run(st, sp, i, T_MAX):
                complete = False
                break
        if not complete:
            break
        MRup = st.regret_up().max(axis=1)
        MRlo = st.regret_lo().max(axis=1)
        best_up = min(MRup[i] for i in active)
        active = [i for i in active if not (MRlo[i] > best_up)]
        holder["active"] = active
    choice = choose()
    return _finish(ArmResult("B2", int(choice), sp.n_runs, sp.cpu_seconds, epsilon_of(st, int(choice))), sp, snaps, checkpoints)


# --------------------------------------------------------------------------- B3
def run_b3(runtimes, seed: int, budget: float, family: Sequence[Utility] | None = None, delta: float = DELTA,
           budget_unit: str = "cpu_seconds", checkpoints=(), sample_tiebreak: str = DEFAULT_SAMPLE_TIEBREAK) -> ArmResult:
    _, sp, st = _new(runtimes, seed, budget, family, delta, budget_unit=budget_unit, checkpoints=checkpoints)
    snaps: dict = {}
    _attach(sp, snaps, lambda: _mm_quantities(st)[0])
    while not sp.exhausted():
        istar, _, _, s, _ = _mm_quantities(st, sample_tiebreak)
        for q in dict.fromkeys([istar, s]):
            _run(st, sp, q, T_MAX)
    istar = _mm_quantities(st)[0]
    res = _finish(ArmResult("B3", istar, sp.n_runs, sp.cpu_seconds, epsilon_of(st, istar)), sp, snaps, checkpoints)
    res.counts = sp.counts.copy()    # type: ignore[attr-defined]
    return res


# --------------------------------------------------------------------------- M
def run_m(
    runtimes,
    seed: int,
    budget: float,
    family: Sequence[Utility] | None = None,
    delta: float = DELTA,
    initial_captime: float = CAPTIME_SCHEDULE[0],
    epsilon_target: float | None = None,
    record_trace: bool = False,
    budget_unit: str = "cpu_seconds",
    checkpoints=(),
    sample_tiebreak: str = DEFAULT_SAMPLE_TIEBREAK,
) -> ArmResult:
    _, sp, st = _new(runtimes, seed, budget, family, delta, budget_unit=budget_unit, checkpoints=checkpoints)
    snaps: dict = {}
    _attach(sp, snaps, lambda: _mm_quantities(st)[0])
    cap = _Captimes(st.N, initial_captime)
    trace = []
    while not sp.exhausted():
        istar, cstar, jstar, s, cs = _mm_quantities(st, sample_tiebreak)
        if epsilon_target is not None and st.n.min() >= 1 and epsilon_of(st, istar) <= epsilon_target:
            break
        plan = {}
        for q, v in ((istar, cstar), (jstar, cstar), (s, cs)):
            plan.setdefault(q, v)
        for q, v in plan.items():
            cap.maybe_raise(st, q, v)
            _run(st, sp, q, cap.k[q])
        if record_trace:
            i_now = _mm_quantities(st)[0]
            trace.append((sp.n_runs, i_now, epsilon_of(st, i_now)))
    istar = _mm_quantities(st)[0]
    res = ArmResult("M", istar, sp.n_runs, sp.cpu_seconds, epsilon_of(st, istar), trace)
    res.captimes = cap.k.copy()      # type: ignore[attr-defined]
    res.state = st                   # type: ignore[attr-defined]
    return _finish(res, sp, snaps, checkpoints)


# --------------------------------------------------------------------------- C1 / C2
def _run_coup_single(name: str, w: Utility, runtimes, seed: int, budget: float, delta: float,
                     initial_captime: float = CAPTIME_SCHEDULE[0], budget_unit: str = "cpu_seconds",
                     checkpoints=()) -> ArmResult:
    _, sp, st = _new(runtimes, seed, budget, [w], delta, m_union=1, budget_unit=budget_unit, checkpoints=checkpoints)
    snaps: dict = {}
    _attach(sp, snaps, lambda: _argmax(st.muhat()[:, 0]))
    cap = _Captimes(st.N, initial_captime)
    while not sp.exhausted():
        mu = st.muhat()[:, 0]
        h = _argmax(mu)
        ub = st.upper()[:, 0].copy()
        ub[h] = -np.inf
        l = _argmax(ub) if st.N > 1 else h
        for q in dict.fromkeys([h, l]):
            cap.maybe_raise(st, q, 0)
            _run(st, sp, q, cap.k[q])
    h = _argmax(st.muhat()[:, 0])
    return _finish(ArmResult(name, h, sp.n_runs, sp.cpu_seconds, None), sp, snaps, checkpoints)


def run_c1(runtimes, seed: int, budget: float, family: Sequence[Utility] | None = None, delta: float = DELTA,
           budget_unit: str = "cpu_seconds", checkpoints=()) -> ArmResult:
    return _run_coup_single("C1", midpoint_utility(family), runtimes, seed, budget, delta,
                            budget_unit=budget_unit, checkpoints=checkpoints)


def run_c2(runtimes, seed: int, budget: float, family: Sequence[Utility] | None = None, delta: float = DELTA,
           budget_unit: str = "cpu_seconds", checkpoints=()) -> ArmResult:
    return _run_coup_single("C2", captime_marginalised_utility(), runtimes, seed, budget, delta,
                            budget_unit=budget_unit, checkpoints=checkpoints)


ARMS = {"B1": run_b1, "B2": run_b2, "B3": run_b3, "C1": run_c1, "C2": run_c2, "M": run_m}
