import numpy as np
import pytest

from ic046.sampler import InstanceStreams, ReplaySampler, capped_sample


@pytest.mark.parametrize("k", [100, 200, 400, 800, 1600, 3200, 5000, 1, 4999.9])
@pytest.mark.parametrize("r", [0.01, 50.0, 100.0, 333.3, 4999.81, 10000.0])
def test_capped_sample_and_finish_flag(r, k):
    y, fin = capped_sample(r, k)
    expected_fin = (r <= k) and (r != 10000.0)
    assert fin == expected_fin
    if fin:
        assert y == min(r, k) == r
    else:
        assert y == k


def test_stored_10000_is_censored_at_every_captime():
    for k in (100, 1000, 4999.99, 5000):
        y, fin = capped_sample(10000.0, k)
        assert not fin and y == k


def test_max_runtime_finishes_at_5000():
    assert capped_sample(4999.81, 5000) == (4999.81, True)


def test_captime_above_5000_rejected():
    with pytest.raises(ValueError):
        capped_sample(10.0, 5001)


def test_streams_identical_across_samplers_and_budget_cap(toy_matrix):
    a = ReplaySampler(toy_matrix, seed=7, budget=50, budget_unit="runs")
    b = ReplaySampler(toy_matrix, seed=7, budget=50, budget_unit="runs")
    # Different interleavings; the n-th run of candidate i must see the same instance.
    seq_a = [a.streams.get(2, n) for n in range(10)]
    for i in (0, 1, 3):
        b.streams.get(i, 5)
    seq_b = [b.streams.get(2, n) for n in range(10)]
    assert seq_a == seq_b
    assert seq_a != [ReplaySampler(toy_matrix, seed=8, budget=1, budget_unit="runs").streams.get(2, n) for n in range(10)]
    for _ in range(50):
        a.run(0, 5000)
    assert a.exhausted()
    with pytest.raises(RuntimeError):
        a.run(0, 5000)


def test_streams_uniform_over_instances():
    s = InstanceStreams(200, 1, seed=0)
    draws = np.array([s.get(0, n) for n in range(20000)])
    assert draws.min() == 0 and draws.max() == 199
    counts = np.bincount(draws, minlength=200)
    assert counts.min() > 50 and counts.max() < 160
