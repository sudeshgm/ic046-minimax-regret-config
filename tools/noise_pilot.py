#!/usr/bin/env python3
"""Baselines-only noise pilot (B1, B2, B3), seeds 0..99, on the capped-CPU-seconds
grid of PREREG_DRAFT.md [CLOSED-F]. A noise estimate recorded before freeze, not
a result of the claim. Arms M, C1, C2 are not run; the headroom gate and the
decision rules are not computed.

One pass per (arm, seed) to the largest budget with checkpoints at the smaller grid
budgets. The sampler fires a checkpoint exactly where the arm would stop under that
budget, so each snapshot equals an independent run with that budget (tested in
tests/test_budget.py; re-checked here on the real train matrix for a subset).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from ic046 import arms, budget, data, evaluate  # noqa: E402

ARMS = ("B1", "B2", "B3")
PAIRS = (("B1", "B2"), ("B1", "B3"), ("B2", "B3"))


def _one(args):
    arm, seed, grid = args
    train, held, _ = data.load_matrices()
    mr = evaluate.max_regret(held)
    res = arms.ARMS[arm](train, seed, grid[-1], checkpoints=grid[:-1])
    out = []
    for b in grid:
        choice, n_runs, cpu = res.snapshots[float(b)]
        out.append({"arm": arm, "seed": seed, "budget": float(b), "choice": int(choice),
                    "n_runs": int(n_runs), "cpu_seconds": float(cpu), "heldout_max_regret": float(mr[choice])})
    return out


def _check(args):
    arm, seed, b, grid = args
    train, _, _ = data.load_matrices()
    one = arms.ARMS[arm](train, seed, grid[-1], checkpoints=grid[:-1])
    ind = arms.ARMS[arm](train, seed, b)
    return {"arm": arm, "seed": seed, "budget": float(b),
            "equal": one.snapshots[float(b)] == (ind.choice, ind.n_runs, ind.cpu_seconds)}


def summarise(records, grid, seeds):
    reg = {a: np.array([[next(r["heldout_max_regret"] for r in records if r["arm"] == a and r["seed"] == s and r["budget"] == b)
                         for b in grid] for s in seeds]) for a in ARMS}
    runs = {a: np.array([[next(r["n_runs"] for r in records if r["arm"] == a and r["seed"] == s and r["budget"] == b)
                          for b in grid] for s in seeds]) for a in ARMS}
    cpu = {a: np.array([[next(r["cpu_seconds"] for r in records if r["arm"] == a and r["seed"] == s and r["budget"] == b)
                         for b in grid] for s in seeds]) for a in ARMS}
    n = len(seeds)
    per_arm = {}
    for a in ARMS:
        per_arm[a] = [{"budget": float(b), "mean": float(reg[a][:, j].mean()), "sd": float(reg[a][:, j].std(ddof=1)),
                       "se": float(reg[a][:, j].std(ddof=1) / np.sqrt(n)),
                       "mean_n_runs": float(runs[a][:, j].mean()), "mean_cpu_seconds": float(cpu[a][:, j].mean()),
                       "max_overshoot_s": float((cpu[a][:, j] - b).max())}
                      for j, b in enumerate(grid)]
    pairs = {}
    for a, c in PAIRS:
        d = reg[a] - reg[c]
        pairs[f"{a}-{c}"] = [{"budget": float(b), "mean": float(d[:, j].mean()), "sd": float(d[:, j].std(ddof=1)),
                              "se": float(d[:, j].std(ddof=1) / np.sqrt(n)),
                              "frac_seeds_nonzero": float((d[:, j] != 0).mean())}
                             for j, b in enumerate(grid)]
    return per_arm, pairs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=REPO / "pilot" / "noise_pilot_b1b2b3.json")
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    seeds = list(range(100))
    train, _, _ = data.load_matrices()
    mu = budget.mean_capped_runtime(train)
    grid = list(budget.cpu_grid(mu))
    primary = budget.primary_cpu_budget(mu)
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        records = [r for chunk in ex.map(_one, [(arm, s, grid) for arm in ARMS for s in seeds]) for r in chunk]
        t_main = time.time() - t0
        checks = list(ex.map(_check, [(arm, s, b, grid) for arm in ARMS for s in (0, 1) for b in grid[:4]]))
    per_arm, pairs = summarise(records, grid, seeds)
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    out = {
        "description": "Baselines-only (B1, B2, B3) noise pilot, seeds 0..99, capped-CPU-seconds grid. "
                       "Noise estimate recorded before freeze; not a result of the claim. M, C1, C2 not run; "
                       "headroom gate and decision rules not computed.",
        "code_commit": head,
        "mu_s": mu, "grid_s": grid, "primary_budget_s": primary, "seeds": seeds,
        "metric": "held-out max-over-U regret of the returned candidate (ic046.evaluate.max_regret on the held-out matrix)",
        "snapshot_method": "one pass per (arm, seed) to the largest budget; checkpoint snapshots equal independent runs by construction",
        "snapshot_checks_vs_independent_runs": checks,
        "wall_seconds_main_pass": t_main,
        "summary_per_arm": per_arm,
        "summary_pairwise_differences_paired_by_seed": pairs,
        "records": records,
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"main pass {t_main:.1f} s; checks all equal: {all(c['equal'] for c in checks)}; wrote {a.out}")


if __name__ == "__main__":
    main()
