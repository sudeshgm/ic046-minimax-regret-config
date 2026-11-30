#!/usr/bin/env python3
"""Baselines-only noise pilot (B1, B2, B3), seeds 0..99, on the capped-CPU-seconds
grid of PREREG_DRAFT.md [CLOSED-F]. A noise estimate recorded before freeze, not
a result of the claim. Arms M, C1, C2 are not run; the headroom gate and the
decision rules are not computed.

One pass per (arm, seed) to the largest budget with checkpoints at the smaller grid
budgets. The sampler fires a checkpoint exactly where the arm would stop under that
budget, so each snapshot equals an independent run with that budget (tested in
tests/test_budget.py; re-checked here on the real train matrix for a subset).

--sample-tiebreak selects B3's sampling tie-break ("nmin", default: fewest
samples, then lowest index; "index": the earlier lowest-index alternative). It
changes only who B3 samples; B1 and B2 are unaffected. The recorded lowest-index
pilot outputs (pilot/noise_pilot_b1b2b3.json, pilot/NOISE_PILOT.md) are never
written: the script refuses an --out that resolves to either path.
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
PROTECTED_OUTPUTS = (REPO / "pilot" / "noise_pilot_b1b2b3.json", REPO / "pilot" / "NOISE_PILOT.md")
PAIRS = (("B1", "B2"), ("B1", "B3"), ("B2", "B3"))


def _kw(arm, tiebreak):
    return {"sample_tiebreak": tiebreak} if arm == "B3" else {}


def _one(args):
    arm, seed, grid, tiebreak = args
    train, held, _ = data.load_matrices()
    mr = evaluate.max_regret(held)
    res = arms.ARMS[arm](train, seed, grid[-1], checkpoints=grid[:-1], **_kw(arm, tiebreak))
    out = []
    for b in grid:
        choice, n_runs, cpu = res.snapshots[float(b)]
        out.append({"arm": arm, "seed": seed, "budget": float(b), "choice": int(choice),
                    "n_runs": int(n_runs), "cpu_seconds": float(cpu), "heldout_max_regret": float(mr[choice])})
    return out


def _check(args):
    arm, seed, b, grid, tiebreak = args
    train, _, _ = data.load_matrices()
    one = arms.ARMS[arm](train, seed, grid[-1], checkpoints=grid[:-1], **_kw(arm, tiebreak))
    ind = arms.ARMS[arm](train, seed, b, **_kw(arm, tiebreak))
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
    p.add_argument("--out", type=Path, default=REPO / "pilot" / "noise_pilot_b1b2b3_nmin.json")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--sample-tiebreak", choices=arms.SAMPLE_TIEBREAKS, default=arms.DEFAULT_SAMPLE_TIEBREAK,
                   help="B3 sampling tie-break (only who is sampled; B1, B2 unaffected)")
    a = p.parse_args()
    out = a.out.resolve()
    if any(out == q.resolve() for q in PROTECTED_OUTPUTS):
        print(f"refusing to write {out}: recorded pilot output", file=sys.stderr)
        return 2
    seeds = list(range(100))
    train, _, _ = data.load_matrices()
    mu = budget.mean_capped_runtime(train)
    grid = list(budget.cpu_grid(mu))
    primary = budget.primary_cpu_budget(mu)
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        records = [r for chunk in ex.map(_one, [(arm, s, grid, a.sample_tiebreak) for arm in ARMS for s in seeds]) for r in chunk]
        t_main = time.time() - t0
        checks = list(ex.map(_check, [(arm, s, b, grid, a.sample_tiebreak) for arm in ARMS for s in (0, 1) for b in grid[:4]]))
    per_arm, pairs = summarise(records, grid, seeds)
    # Implementation check (not a result of the claim): B3 per-candidate run counts at the
    # primary budget, seeds 0-2, under the selected and the as-written tie-break.
    b3_counts = {}
    for tb in dict.fromkeys([a.sample_tiebreak, "index"]):
        b3_counts[tb] = {}
        for s in (0, 1, 2):
            cnt = arms.run_b3(train, s, primary, sample_tiebreak=tb).counts
            b3_counts[tb][str(s)] = {"counts_by_candidate_index": [int(x) for x in cnt],
                                     "n_sampled_of_42": int((cnt > 0).sum()),
                                     "top_counts": [int(x) for x in sorted(cnt, reverse=True)[:5]]}
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    result = {
        "description": f"Baselines-only (B1, B2, B3) noise pilot, B3 sampling tie-break '{a.sample_tiebreak}', seeds 0..99, capped-CPU-seconds grid. "
                       "Noise estimate recorded before freeze; not a result of the claim. M, C1, C2 not run; "
                       "headroom gate and decision rules not computed.",
        "code_commit": head,
        "sample_tiebreak_b3": a.sample_tiebreak,
        "b3_counts_at_primary_budget_implementation_check": b3_counts,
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
    a.out.write_text(json.dumps(result, indent=1))
    print(f"main pass {t_main:.1f} s; checks all equal: {all(c['equal'] for c in checks)}; wrote {a.out}")


if __name__ == "__main__":
    raise SystemExit(main())
