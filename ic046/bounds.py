"""Anytime Hoeffding-Azuma confidence bounds over candidates x U ([CLOSED-A])."""
from __future__ import annotations

from typing import Sequence

import numpy as np

from .utilities import Utility

DELTA = 0.05


def rad(n, n_candidates: int, m: int, delta: float = DELTA):
    """rad(n) = sqrt( ln(2 N m n (n+1) / delta) / (2 n) ); +inf for n = 0."""
    n = np.asarray(n, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.sqrt(np.log(2.0 * n_candidates * m * n * (n + 1.0) / delta) / (2.0 * n))
    return np.where(n >= 1, r, np.inf)


class BoundState:
    """Sufficient statistics n_i, A_i(u), B_i(u) and derived bounds."""

    def __init__(self, n_candidates: int, family: Sequence[Utility], delta: float = DELTA, m_union: int | None = None):
        self.N = n_candidates
        self.family = list(family)
        self.m = len(self.family)
        self.m_union = self.m if m_union is None else m_union
        self.delta = delta
        self.n = np.zeros(n_candidates, dtype=np.int64)
        self.A = np.zeros((n_candidates, self.m))
        self.B = np.zeros((n_candidates, self.m))

    # --- updates -------------------------------------------------------
    def endpoints(self, y: float, finished: bool, k: float) -> tuple[np.ndarray, np.ndarray]:
        if finished:
            v = np.array([float(u(np.array(y))) for u in self.family])
            return v, v.copy()
        a = np.zeros(self.m)
        b = np.array([float(u.ubar(np.array(k))) for u in self.family])
        return a, b

    def update(self, i: int, y: float, finished: bool, k: float) -> None:
        a, b = self.endpoints(y, finished, k)
        self.n[i] += 1
        self.A[i] += a
        self.B[i] += b

    # --- bounds --------------------------------------------------------
    def radius(self) -> np.ndarray:
        return rad(self.n, self.N, self.m_union, self.delta)

    def lower(self) -> np.ndarray:
        n = self.n[:, None]
        with np.errstate(invalid="ignore", divide="ignore"):
            L = self.A / np.maximum(n, 1) - self.radius()[:, None]
        L = np.where(n >= 1, L, 0.0)
        return np.clip(L, 0.0, 1.0)

    def upper(self) -> np.ndarray:
        n = self.n[:, None]
        with np.errstate(invalid="ignore", divide="ignore"):
            Ub = self.B / np.maximum(n, 1) + self.radius()[:, None]
        Ub = np.where(n >= 1, Ub, 1.0)
        return np.clip(Ub, 0.0, 1.0)

    def muhat(self) -> np.ndarray:
        n = self.n[:, None]
        return np.where(n >= 1, (self.A + self.B) / (2.0 * np.maximum(n, 1)), 0.5)

    def slack(self) -> np.ndarray:
        """Censoring slack cs_i(u) = (B - A) / n (0 if n = 0)."""
        n = self.n[:, None]
        return np.where(n >= 1, (self.B - self.A) / np.maximum(n, 1), 0.0)

    # --- regret bounds (j ranges over all candidates) -------------------
    def regret_hat(self) -> np.ndarray:
        mu = self.muhat()
        return mu.max(axis=0)[None, :] - mu

    def regret_up(self) -> np.ndarray:
        return np.maximum(0.0, self.upper().max(axis=0)[None, :] - self.lower())

    def regret_lo(self) -> np.ndarray:
        return np.maximum(0.0, self.lower().max(axis=0)[None, :] - self.upper())


def minimax_regret_values(mu: np.ndarray) -> np.ndarray:
    """mu: (N, m) expected utilities -> max-over-U regret of every candidate."""
    return (mu.max(axis=0)[None, :] - mu).max(axis=1)
