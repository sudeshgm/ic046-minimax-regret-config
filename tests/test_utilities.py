import numpy as np
import pytest

from ic046.bounds import BoundState
from ic046.utilities import (
    LL_KAPPA0,
    STEP_CAPTIMES,
    _loglaplace_cdf,
    captime_marginalised_utility,
    default_family,
    midpoint_utility,
    point_identified,
    utility_matrix,
)

FAM = default_family()
SCHEDULE = (100.0, 200.0, 400.0, 800.0, 1600.0, 3200.0, 5000.0)
T = np.concatenate([np.linspace(0, 6000, 6001), [10000.0, np.inf]])


def test_family_size_and_range():
    assert len(FAM) == 10
    for u in FAM + [midpoint_utility(), captime_marginalised_utility()]:
        v = u(T)
        assert np.all((v >= 0) & (v <= 1))
        assert np.all(np.diff(v[np.isfinite(T)]) <= 1e-12)        # non-increasing
        assert np.all(v[T > 5000] == 0)                            # 0 beyond 5000 s
        assert float(u.ubar(np.array(5000.0))) == 0.0              # identified by a 5000 s run
    for u in FAM[5:]:                                              # truncated log-Laplace
        v = u(T)
        assert np.all(v[T >= 5000] == 0)
        assert np.allclose(v, u(np.minimum(T, 5000)))              # function of min(t, 5000)


def test_truncated_loglaplace_matches_rescaled_form():
    t = np.linspace(0, 5000, 501)
    for k0, u in zip(LL_KAPPA0, FAM[5:]):
        ull = 1 - _loglaplace_cdf(t, k0, 1.0)
        ull5 = 1 - _loglaplace_cdf(np.array(5000.0), k0, 1.0)
        assert np.allclose(u(t), (ull - ull5) / (1 - ull5))
        assert u(np.array(0.0)) == pytest.approx(1.0)


def test_stored_unsolved_gets_zero_utility():
    um = utility_matrix(FAM, np.array([[10000.0, 1.0]]))
    assert np.all(um[:, 0, 0] == 0) and np.all(um[:, 0, 1] > 0)


@pytest.mark.parametrize("k", SCHEDULE)
def test_point_identified_set(k):
    mask = point_identified(FAM, k)
    expected = [c <= k for c in STEP_CAPTIMES] + [k >= 5000] * len(LL_KAPPA0)
    assert list(mask) == expected


@pytest.mark.parametrize("k", SCHEDULE)
def test_censored_sample_informs_exactly_point_identified_utilities(k):
    st = BoundState(1, FAM)
    a, b = st.endpoints(y=k, finished=False, k=k)
    mask = point_identified(FAM, k)
    assert np.all((a == b) == mask)
    # Interval contains u(T) for every possible true runtime T > k (including 'unsolved').
    for t in np.concatenate([np.linspace(k + 1e-6, 6000, 200), [np.inf]]):
        v = np.array([float(u(np.array(t))) for u in FAM])
        assert np.all(a - 1e-12 <= v) and np.all(v <= b + 1e-12)
    # Every utility is identified by a finished sample.
    a2, b2 = st.endpoints(y=min(k, 4999.0) * 0.5, finished=True, k=k)
    assert np.all(a2 == b2)


def test_c2_is_mean_of_step_utilities():
    u = captime_marginalised_utility()
    t = np.linspace(0, 6000, 601)
    assert np.allclose(u(t), np.mean([(t <= c) for c in STEP_CAPTIMES], axis=0))
