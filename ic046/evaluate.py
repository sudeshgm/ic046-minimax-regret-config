"""Held-out evaluator: max-over-U regret of a returned candidate, computed from a
full matrix (stored 10000 = not solved within 5000 s). Evaluation helper only."""
from __future__ import annotations

from typing import Sequence

import numpy as np

from .bounds import minimax_regret_values
from .utilities import Utility, default_family, utility_matrix


def expected_utilities(runtimes: np.ndarray, family: Sequence[Utility] | None = None) -> np.ndarray:
    """(N, m) mean utility over the rows of the matrix (uniform over instances)."""
    fam = list(family or default_family())
    um = utility_matrix(fam, runtimes)          # (m, n_inst, N)
    return um.mean(axis=1).T


def max_regret(runtimes: np.ndarray, family: Sequence[Utility] | None = None) -> np.ndarray:
    """Max-over-U regret of every candidate on this matrix."""
    return minimax_regret_values(expected_utilities(runtimes, family))


def regret_of(candidate: int, runtimes: np.ndarray, family: Sequence[Utility] | None = None) -> float:
    return float(max_regret(runtimes, family)[candidate])


def full_data_minimax_solver(runtimes: np.ndarray, family: Sequence[Utility] | None = None) -> int:
    """argmin_i max_u regret (ties -> lowest index)."""
    return int(np.argmin(max_regret(runtimes, family)))


def single_utility_best(runtimes: np.ndarray, utility: Utility) -> int:
    return int(np.argmax(expected_utilities(runtimes, [utility])[:, 0]))
