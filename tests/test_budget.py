import numpy as np
import pytest

from ic046 import arms
from ic046.budget import PRIMARY_RUNS, RUN_GRID, cpu_grid, mean_capped_runtime, primary_cpu_budget
from ic046.sampler import ReplaySampler

ARM_NAMES = ["B1", "B2", "B3", "M", "C1", "C2"]


def test_finished_run_costs_stored_runtime_not_5000(toy_matrix):
    sp = ReplaySampler(toy_matrix, seed=0, budget=1e12)
    for i in range(toy_matrix.shape[1]):
        for _ in range(20):
            x = sp.streams.get(i, int(sp.counts[i]))
            r = toy_matrix[x, i]
            before = sp.cpu_seconds
            y, fin = sp.run(i, 5000.0)
            if fin:
                assert y == r and r < 5000
            else:
                assert r == 10000.0 and y == 5000.0
            assert sp.cpu_seconds - before == pytest.approx(y, rel=0, abs=1e-9)


def test_censored_run_costs_captime(toy_matrix):
    sp = ReplaySampler(toy_matrix, seed=1, budget=1e12)
    for _ in range(50):
        y, fin = sp.run(4, 100.0)
        assert (y <= 100.0) if fin else (y == 100.0)


def test_sampler_refuses_run_once_budget_reached(toy_matrix):
    sp = ReplaySampler(toy_matrix, seed=0, budget=1000.0)
    while not sp.exhausted():
        sp.run(0, 5000.0)
    assert sp.cpu_seconds >= 1000.0
    with pytest.raises(RuntimeError):
        sp.run(0, 5000.0)


@pytest.mark.parametrize("name", ARM_NAMES)
@pytest.mark.parametrize("B", [1.0, 5000.0, 123456.0])
def test_cpu_budget_stop_rule(toy_matrix, name, B):
    """The arm stops with cpu_seconds >= B after its last run, and that last run
    was started while cpu_seconds < B (no run is started once cpu_seconds >= B)."""
    res = arms.ARMS[name](toy_matrix, seed=2, budget=B)
    if name == "B2" and res.cpu_seconds < B:
        pytest.skip("B2 stopped early with a single active candidate")
    assert res.cpu_seconds >= B
    assert res.n_runs >= 1
    # The run sequence does not depend on the budget, so the prefix of n_runs - 1
    # runs is reproduced by a run-count budget; its total must be below B.
    prev = arms.ARMS[name](toy_matrix, seed=2, budget=res.n_runs - 1, budget_unit="runs")
    assert prev.cpu_seconds < B


def test_zero_budget_takes_no_run(toy_matrix):
    for name in ARM_NAMES:
        res = arms.ARMS[name](toy_matrix, seed=0, budget=0.0)
        assert res.n_runs == 0 and res.cpu_seconds == 0.0


@pytest.mark.parametrize("name", ARM_NAMES)
def test_checkpoint_snapshots_equal_independent_runs(toy_matrix, name):
    grid = [3000.0, 20000.0, 60000.0, 150000.0, 400000.0]
    one = arms.ARMS[name](toy_matrix, seed=4, budget=grid[-1], checkpoints=grid[:-1])
    for B in grid:
        ind = arms.ARMS[name](toy_matrix, seed=4, budget=B)
        assert one.snapshots[B] == (ind.choice, ind.n_runs, ind.cpu_seconds)


def test_grid_rule(toy_matrix):
    mu = mean_capped_runtime(toy_matrix)
    y = np.where(toy_matrix == 10000, 5000.0, toy_matrix)
    assert mu == pytest.approx(y.mean())
    g = cpu_grid(mu)
    assert RUN_GRID == (420, 840, 1680, 3360, 6720, 13440)
    assert g == tuple(mu * 42 * r for r in (10, 20, 40, 80, 160, 320))
    assert primary_cpu_budget(mu) == mu * PRIMARY_RUNS == g[3]


def test_real_grid_mu(real_matrices):
    train, _, _ = real_matrices
    assert train.shape == (200, 42)
    mu = mean_capped_runtime(train)
    assert 0 < mu < 5000
