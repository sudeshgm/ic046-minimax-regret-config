"""Utility family U ([CLOSED-C]) and the censoring / informativeness rule.

Every u maps [0, inf) into [0, 1], is non-increasing, and u(t) = 0 for t >= 5000,
so u(T) depends on T only through min(T, 5000). A stored 10000 (unsolved) gets 0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np

T_MAX = 5000.0
STEP_CAPTIMES = (100.0, 300.0, 1000.0, 3000.0, 5000.0)
LL_KAPPA0 = (30.0, 100.0, 300.0, 1000.0, 3000.0)
LL_ALPHA = 1.0


def _loglaplace_cdf(c: np.ndarray, kappa0: float, alpha: float) -> np.ndarray:
    c = np.asarray(c, dtype=float)
    with np.errstate(divide="ignore"):
        lo = 0.5 * (c / kappa0) ** alpha
        hi = 1.0 - 0.5 * (kappa0 / np.maximum(c, 1e-300)) ** alpha
    return np.where(c < kappa0, lo, hi)


@dataclass(frozen=True)
class Utility:
    name: str
    value: Callable[[np.ndarray], np.ndarray]      # u(t), t = runtime (any value >= 0)
    ubar: Callable[[np.ndarray], np.ndarray]       # sup_{t > k} u(t)

    def __call__(self, t):
        return self.value(np.asarray(t, dtype=float))


def step_utility(c: float) -> Utility:
    if not 0 < c <= T_MAX:
        raise ValueError("step threshold must lie in (0, 5000]")
    return Utility(
        name=f"step_{int(c)}",
        value=lambda t, c=c: (np.asarray(t, float) <= c).astype(float),
        ubar=lambda k, c=c: (np.asarray(k, float) < c).astype(float),
    )


def truncated_loglaplace_utility(kappa0: float, alpha: float = LL_ALPHA) -> Utility:
    """u_TLL(t) = 1 - F_K(min(t, 5000)) / F_K(5000), K log-Laplace(kappa0, alpha)."""
    f_max = float(_loglaplace_cdf(np.array(T_MAX), kappa0, alpha))

    def value(t, kappa0=kappa0, alpha=alpha):
        tc = np.minimum(np.asarray(t, float), T_MAX)
        return np.clip(1.0 - _loglaplace_cdf(tc, kappa0, alpha) / f_max, 0.0, 1.0)

    def ubar(k):
        k = np.asarray(k, float)
        return np.where(k >= T_MAX, 0.0, value(k))

    return Utility(name=f"tll_{int(kappa0)}", value=value, ubar=ubar)


def mixture_utility(name: str, members: Sequence[Utility], weights: Sequence[float] | None = None) -> Utility:
    w = np.full(len(members), 1.0 / len(members)) if weights is None else np.asarray(weights, float)
    if not np.isclose(w.sum(), 1.0) or (w < 0).any():
        raise ValueError("weights must be a probability vector")
    return Utility(
        name=name,
        value=lambda t: sum(wi * m(t) for wi, m in zip(w, members)),
        ubar=lambda k: sum(wi * m.ubar(k) for wi, m in zip(w, members)),
    )


def default_family() -> list[Utility]:
    """The m = 10 utilities of PREREG_DRAFT.md section 4, in a fixed order."""
    return [step_utility(c) for c in STEP_CAPTIMES] + [
        truncated_loglaplace_utility(k0) for k0 in LL_KAPPA0
    ]


def midpoint_utility(family: Sequence[Utility] | None = None) -> Utility:
    """C1: pointwise mean of U."""
    return mixture_utility("midpoint", list(family or default_family()))


def captime_marginalised_utility() -> Utility:
    """C2: step utility marginalised over a uniform prior on the step captimes of U."""
    return mixture_utility("marginal_step", [step_utility(c) for c in STEP_CAPTIMES])


def point_identified(family: Sequence[Utility], k: float) -> np.ndarray:
    """Boolean mask: which u are point-identified by a run censored at captime k
    (u identically 0 on (k, inf), i.e. ubar_u(k) == 0)."""
    return np.array([float(u.ubar(np.array(k))) == 0.0 for u in family])


def utility_matrix(family: Sequence[Utility], runtimes: np.ndarray, stored_unsolved: float = 10000.0) -> np.ndarray:
    """Exact utilities from a full (uncensored-at-5000) matrix: shape (m, *runtimes.shape).
    A stored 10000 is 'not solved within 5000 s' and gets u = 0 for every u in U."""
    r = np.asarray(runtimes, float)
    t = np.where(r == stored_unsolved, np.inf, r)
    return np.stack([u(t) for u in family])
