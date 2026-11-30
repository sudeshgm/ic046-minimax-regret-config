import numpy as np
import pytest

from ic046 import arms
from ic046.bounds import BoundState
from ic046.evaluate import full_data_minimax_solver, max_regret, single_utility_best
from ic046.utilities import captime_marginalised_utility, default_family, midpoint_utility

FAM = default_family()


def test_toy_matrix_is_well_posed(toy_matrix):
    i0 = full_data_minimax_solver(toy_matrix)
    assert i0 == 0
    assert single_utility_best(toy_matrix, midpoint_utility()) == 0
    assert single_utility_best(toy_matrix, captime_marginalised_utility()) == 0
    mr = np.sort(max_regret(toy_matrix))
    assert mr[1] - mr[0] > 0.1


@pytest.mark.parametrize("name", ["B1", "B2", "B3", "M", "C1", "C2"])
def test_large_budget_returns_full_data_solver(toy_matrix, name):
    target = full_data_minimax_solver(toy_matrix)
    for seed in (0, 1):
        res = arms.ARMS[name](toy_matrix, seed=seed, budget=6000, budget_unit="runs")
        assert res.choice == target
        assert res.n_runs == 6000 or name == "B2"


@pytest.mark.parametrize("name", ["B1", "B2", "B3", "M", "C1", "C2"])
def test_run_budget_is_a_cap(toy_matrix, name):
    for budget in (1, 7, 50):
        res = arms.ARMS[name](toy_matrix, seed=0, budget=budget, budget_unit="runs")
        assert res.n_runs <= budget


def test_m_captimes_and_trace(toy_matrix):
    res = arms.run_m(toy_matrix, seed=0, budget=500, record_trace=True, budget_unit="runs")
    assert set(res.captimes).issubset(set(arms.CAPTIME_SCHEDULE))
    eps = [e for _, _, e in res.trace]
    assert all(0.0 <= e <= 1.0 for e in eps)
    assert [r for r, _, _ in res.trace] == sorted(r for r, _, _ in res.trace)


def test_runs_at_5000_identify_every_utility(toy_matrix):
    # Runs at 5000 s (B1, B2, B3; M once its captime reaches 5000) point-identify all of U.
    res = arms.run_m(toy_matrix, seed=0, budget=200, initial_captime=5000.0, budget_unit="runs")
    assert np.all(res.state.A == res.state.B)
    assert set(res.captimes) == {5000.0}


def test_real_train_plugin_rule_matches_full_data_solver(real_matrices):
    """Infinite-budget limit on the real train matrix: one exact sample of every
    (instance, candidate) cell at 5000 s; the plug-in i* rule shared by B1, B2,
    B3 and M must equal the full-data minimax-regret solver. Validity check only."""
    train, _, solvers = real_matrices
    assert train.shape == (200, 42)
    st = BoundState(train.shape[1], FAM)
    for x in range(train.shape[0]):
        for i in range(train.shape[1]):
            r = train[x, i]
            fin = (r <= 5000) and (r != 10000)
            st.update(i, r if fin else 5000.0, fin, 5000.0)
    assert np.all(st.A == st.B)
    istar = int(np.argmin(st.regret_hat().max(axis=1)))
    assert istar == full_data_minimax_solver(train)


def test_real_data_encoding(real_matrices):
    train, held, _ = real_matrices
    for m in (train, held):
        assert not np.isnan(m).any()
        assert np.all((m == 10000) | (m < 5000))
