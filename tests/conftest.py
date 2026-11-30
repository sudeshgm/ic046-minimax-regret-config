import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ic046 import data  # noqa: E402


@pytest.fixture(scope="session")
def real_matrices():
    if not data.DEFAULT_CSV.exists():
        pytest.skip("raw data not fetched (run tools/fetch_data.py)")
    return data.load_matrices()


@pytest.fixture
def toy_matrix():
    """Small synthetic matrix (instances x candidates) with a clear minimax-regret
    winner that also maximises C1's and C2's utilities. Toy data, not study data."""
    rng = np.random.default_rng(12345)
    n_inst = 40
    base = rng.uniform(1, 4, size=n_inst)                     # log10 seconds
    cols = []
    for shift in (0.0, 0.5, 0.9, 1.3, 1.8):                   # candidate 0 dominates
        r = 10 ** (base + shift)
        r = np.where(r >= 5000, 10000.0, r)
        cols.append(r)
    return np.stack(cols, axis=1)
