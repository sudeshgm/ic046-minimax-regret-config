import math

import numpy as np

from ic046 import arms
from ic046.bounds import BoundState, minimax_regret_values, rad
from ic046.evaluate import expected_utilities
from ic046.utilities import default_family

FAM = default_family()


def test_rad_formula():
    N, m, d = 42, 10, 0.05
    for n in (1, 2, 10, 80, 1000):
        assert rad(n, N, m, d) == math.sqrt(math.log(2 * N * m * n * (n + 1) / d) / (2 * n))
    assert np.isinf(rad(0, N, m, d))


def test_bounds_ordering_and_epsilon_definition(toy_matrix):
    res = arms.run_m(toy_matrix, seed=3, budget=400, budget_unit="runs")
    st = res.state
    L, Ub, mu = st.lower(), st.upper(), st.muhat()
    assert np.all(L <= mu + 1e-12) and np.all(mu <= Ub + 1e-12)
    assert np.all(st.regret_lo() <= st.regret_up() + 1e-12)
    i = res.choice
    eps = max(0.0, (Ub.max(axis=0) - L[i]).max())
    assert res.epsilon == min(1.0, eps)
    assert res.epsilon >= st.regret_hat()[i].max() - 1e-12


def test_regret_bounds_bracket_truth_whenever_means_are_bracketed():
    """Algebraic check: for random states, if L <= mu <= Ub then Rlo <= R <= Rup."""
    rng = np.random.default_rng(0)
    for _ in range(200):
        N, m = 6, 4
        mu = rng.uniform(size=(N, m))
        lo = np.clip(mu - rng.uniform(0, 0.3, size=(N, m)), 0, 1)
        up = np.clip(mu + rng.uniform(0, 0.3, size=(N, m)), 0, 1)
        R = mu.max(axis=0) - mu
        Rup = np.maximum(0, up.max(axis=0) - lo)
        Rlo = np.maximum(0, lo.max(axis=0) - up)
        assert np.all(Rlo <= R + 1e-12) and np.all(R <= Rup + 1e-12)


def test_m_epsilon_upper_bounds_true_regret_on_good_event(toy_matrix):
    """Toy check: whenever all true means lie inside the bounds (event E), the
    certificate epsilon_t bounds the true max-over-U regret of i*_t."""
    mu_true = expected_utilities(toy_matrix, FAM)
    R_true = minimax_regret_values(mu_true)
    for seed in range(5):
        res = arms.run_m(toy_matrix, seed=seed, budget=300, budget_unit="runs")
        st = res.state
        on_E = np.all(st.lower() <= mu_true + 1e-12) and np.all(mu_true <= st.upper() + 1e-12)
        assert on_E          # deterministic for these seeds; checks the construction, not coverage
        assert R_true[res.choice] <= res.epsilon + 1e-12


def test_worst_case_bound_closed_g(toy_matrix):
    """[CLOSED-G] with uniform allocation at 5000 s (g = 0): on E,
    epsilon <= R* + 8 rad(n) and R(i*) <= R* + 4 rad(n)."""
    N = toy_matrix.shape[1]
    mu_true = expected_utilities(toy_matrix, FAM)
    R_true = minimax_regret_values(mu_true)
    for seed in range(3):
        res = arms.run_b1(toy_matrix, seed=seed, budget=N * 60, budget_unit="runs")
        n = 60
        r = float(rad(n, N, len(FAM)))
        assert R_true[res.choice] <= R_true.min() + 4 * r + 1e-12
        assert res.epsilon <= R_true.min() + 8 * r + 1e-12
