import inspect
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
NMIN_PILOT = Path(__file__).resolve().parents[1] / "pilot" / "noise_pilot_b1b2b3_nmin.json"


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
def test_default_b3_is_nmin_and_index_reproduces_as_written(toy_matrix, seed):
    for B in (20000.0, 200000.0):
        ch, n, cpu, counts = _reference_b3(toy_matrix, seed, B)
        idx = arms.run_b3(toy_matrix, seed, B, sample_tiebreak="index")
        assert (idx.choice, idx.n_runs, idx.cpu_seconds) == (ch, n, cpu)
        assert np.array_equal(idx.counts, counts)
        dflt = arms.run_b3(toy_matrix, seed, B)
        nmin = arms.run_b3(toy_matrix, seed, B, sample_tiebreak="nmin")
        assert (dflt.choice, dflt.n_runs, dflt.cpu_seconds) == (nmin.choice, nmin.n_runs, nmin.cpu_seconds)
        assert np.array_equal(dflt.counts, nmin.counts)


def test_defaults_are_nmin(toy_matrix):
    assert arms.DEFAULT_SAMPLE_TIEBREAK == "nmin"
    for f in (arms._mm_quantities, arms.run_b3, arms.run_m):
        assert inspect.signature(f).parameters["sample_tiebreak"].default == "nmin"
    st = _tied_state(toy_matrix)
    assert arms._mm_quantities(st) == arms._mm_quantities(st, "nmin")
    # Toy-matrix call of M: default equals explicit nmin.
    d = arms.run_m(toy_matrix, 0, 300, budget_unit="runs")
    n = arms.run_m(toy_matrix, 0, 300, budget_unit="runs", sample_tiebreak="nmin")
    x = arms.run_m(toy_matrix, 0, 300, budget_unit="runs", sample_tiebreak="index")
    assert (d.choice, d.n_runs, d.cpu_seconds, d.epsilon) == (n.choice, n.n_runs, n.cpu_seconds, n.epsilon)
    assert np.array_equal(d.state.n, n.state.n)
    assert x.n_runs == 300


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


def _check_against_pilot(train, path, **kw):
    rec = json.loads(path.read_text())["records"]
    grid = budget.cpu_grid(budget.mean_capped_runtime(train))
    res = arms.run_b3(train, 0, grid[1], checkpoints=grid[:1], **kw)
    for b in grid[:2]:
        r = next(x for x in rec if x["arm"] == "B3" and x["seed"] == 0 and x["budget"] == float(b))
        assert res.snapshots[float(b)] == (r["choice"], r["n_runs"], r["cpu_seconds"])


def test_b3_matches_recorded_pilots_on_real_data(real_matrices):
    if not (OLD_PILOT.exists() and NMIN_PILOT.exists()):
        pytest.skip("recorded pilot outputs not present")
    train, _, _ = real_matrices
    _check_against_pilot(train, OLD_PILOT, sample_tiebreak="index")
    _check_against_pilot(train, NMIN_PILOT)
    _check_against_pilot(train, NMIN_PILOT, sample_tiebreak="nmin")


def test_noise_pilot_refuses_recorded_outputs(tmp_path):
    import subprocess, sys
    repo = Path(__file__).resolve().parents[1]
    for target in ("pilot/noise_pilot_b1b2b3.json", "pilot/NOISE_PILOT.md", "pilot/../pilot/noise_pilot_b1b2b3.json"):
        p = repo / target
        before = p.read_bytes() if p.exists() else None
        r = subprocess.run([sys.executable, str(repo / "tools" / "noise_pilot.py"), "--out", str(p)],
                           capture_output=True, text=True, cwd=repo)
        assert r.returncode != 0
        assert (p.read_bytes() if p.exists() else None) == before
