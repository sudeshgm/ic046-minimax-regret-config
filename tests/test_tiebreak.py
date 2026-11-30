import json
from pathlib import Path

import numpy as np
import pytest

from ic046 import arms, budget
from ic046.bounds import BoundState
from ic046.sampler import ReplaySampler
from ic046.utilities import default_family

FAM = default_family()
OLD_PILOT = Path(__file__).resolve().parents[1] / "pilot" / "noise_pilot_b1b2b3.json"


def _reference_mm(st):
    """As-written [CLOSED-A] quantities (copy of the original rule, lowest index on ties)."""
    MRhat = st.regret_hat().max(axis=1)
    Rup, Rlo, Ub = st.regret_up(), st.regret_lo(), st.upper()
    istar = int(np.argmin(MRhat))
    cstar = int(np.argmax(Rup[istar]))
    col = Ub[:, cstar]
    ties = np.flatnonzero(col == col.max())
    others = ties[ties != istar]
    jstar = int(others[0]) if others.size else int(ties[0])
    c = Rup.argmax(axis=1)
    lo = Rlo[np.arange(st.N), c].astype(float)
    lo[istar] = np.inf
    s = int(np.argmin(lo))
    return istar, cstar, jstar, s, int(c[s])


def _reference_b3(runtimes, seed, B):
    sp = ReplaySampler(runtimes, seed=seed, budget=B)
    st = BoundState(sp.n_candidates, FAM)
    while not sp.exhausted():
        istar, _, _, s, _ = _reference_mm(st)
        for q in dict.fromkeys([istar, s]):
            if sp.exhausted():
                break
            y, fin = sp.run(q, 5000.0)
            st.update(q, y, fin, 5000.0)
    return _reference_mm(st)[0], sp.n_runs, sp.cpu_seconds, sp.counts.copy()


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_default_b3_reproduces_as_written(toy_matrix, seed):
    for B in (20000.0, 200000.0):
        ch, n, cpu, counts = _reference_b3(toy_matrix, seed, B)
        res = arms.run_b3(toy_matrix, seed, B)
        assert (res.choice, res.n_runs, res.cpu_seconds) == (ch, n, cpu)
        assert np.array_equal(res.counts, counts)
        res2 = arms.run_b3(toy_matrix, seed, B, sample_tiebreak="index")
        assert (res2.choice, res2.n_runs, res2.cpu_seconds) == (ch, n, cpu)


def _tied_state(toy_matrix):
    """Few samples, so the clipped bounds tie (Rlo = 0, Ub = 1) for every candidate."""
    sp = ReplaySampler(toy_matrix, seed=0, budget=1e12)
    st = BoundState(sp.n_candidates, FAM)
    for i, reps in enumerate([3, 2, 0, 1, 0]):
        for _ in range(reps):
            y, fin = sp.run(i, 5000.0)
            st.update(i, y, fin, 5000.0)
    return st


def test_nmin_uses_score_then_n_then_index(toy_matrix):
    st = _tied_state(toy_matrix)
    istar, cstar, jstar, s, cs = arms._mm_quantities(st, "nmin")
    assert istar == arms._mm_quantities(st, "index")[0]            # choice unaffected
    Rup, Rlo, Ub = st.regret_up(), st.regret_lo(), st.upper()
    c = Rup.argmax(axis=1)
    keys = {i: (Rlo[i, c[i]], int(st.n[i]), i) for i in range(st.N) if i != istar}
    assert s == min(keys, key=keys.get)
    col = Ub[:, cstar]
    tied = [j for j in range(st.N) if col[j] == col.max()]
    pool = [j for j in tied if j != istar] or tied
    assert jstar == min(pool, key=lambda j: (int(st.n[j]), j))


def test_nmin_and_index_differ_when_bounds_tie(toy_matrix):
    st = _tied_state(toy_matrix)
    assert np.all(st.regret_lo() == 0)
    a = arms._mm_quantities(st, "index")
    b = arms._mm_quantities(st, "nmin")
    assert a[0] == b[0]
    assert (a[2], a[3]) != (b[2], b[3])
    assert st.n[b[3]] == 0                                          # an unsampled candidate is challenged


def test_unknown_tiebreak_rejected(toy_matrix):
    with pytest.raises(ValueError):
        arms.run_b3(toy_matrix, 0, 1000.0, sample_tiebreak="random")


def test_default_b3_matches_recorded_pilot_on_real_data(real_matrices):
    if not OLD_PILOT.exists():
        pytest.skip("as-written pilot output not present")
    train, held, _ = real_matrices
    rec = json.loads(OLD_PILOT.read_text())["records"]
    grid = budget.cpu_grid(budget.mean_capped_runtime(train))
    res = arms.run_b3(train, 0, grid[1], checkpoints=grid[:1])
    for b in grid[:2]:
        r = next(x for x in rec if x["arm"] == "B3" and x["seed"] == 0 and x["budget"] == float(b))
        assert res.snapshots[float(b)] == (r["choice"], r["n_runs"], r["cpu_seconds"])
