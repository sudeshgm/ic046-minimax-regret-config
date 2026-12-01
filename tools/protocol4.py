#!/usr/bin/env python3
"""IC046 Protocol 4 (PROTOCOL4_PREREG.md): train-only eligibility gate, fresh split per seed,
AUC endpoint, reducible-regret effect size, C1 binding, one-sided tests with Holm.

Subcommands, in order:
  validity   section 7 checks (file hashes, loaders, layouts, code identity, reproductions, tests)
  gate       section 3 train-only eligibility gate on every candidate dataset
  arms       section 5 runs (B1, B2, B3, C1, M) on eligible datasets, seed count from section 6
  decide     sections 8-9: per-dataset tests, Holm, r, decision (and FAILURE_REPORT.md on KILL)

gate / arms / decide refuse to run unless PROTOCOL4_PREREG.githash exists, PROTOCOL4_PREREG.md is
unchanged since that commit, and validity passed. ic046/ is used unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from ic046 import arms, budget, evaluate  # noqa: E402
from ic046.bounds import minimax_regret_values  # noqa: E402
from ic046.sampler import capped_sample  # noqa: E402
from ic046.utilities import default_family, utility_matrix  # noqa: E402

STORED_UNSOLVED = 10000.0
T = 5000.0
OUT = REPO / "results" / "protocol4"
PREREG_HASH = REPO / "PROTOCOL4_PREREG.githash"
IC046_PIN = "b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4"
PROTECTED_BASE = "8c02285c317cebb0cebc9ea08ed6612afb8b3749"
PROTECTED = ["PREREG.md", "PROTOCOL2_PREREG.md", "PROTOCOL3_PREREG.md", "PREREG.githash", "PROTOCOL2_PREREG.githash",
             "PROTOCOL3_PREREG.githash", "ic046", "results/PRIMARY_SAT2023.md", "results/primary_sat2023.json",
             "results/HEADROOM.md", "results/headroom.json", "results/VALIDITY_SAT2023.md", "results/validity_sat2023.json",
             "results/EXPLORATORY_SAT2023.md", "results/exploratory_sat2023.json", "results/protocol2", "results/protocol3",
             "split/instance_split.json", "split/protocol2_sat2024_split.json", "split/protocol3_sat11hand_split.json",
             "tools/protocol2.py", "tools/protocol3.py", "tools/run_study.py"]

# ---------------------------------------------------------------- pre-declared constants (sections 3-9)
GATE_SALT = "ic046-p4-gate"
BOOT_SALT = "ic046-p4-gate-boot"
SEED_SALT = "ic046-p4-seed-"
B_BOOT = 2000
H_BAR = 0.0154
P_ELIGIBLE = 0.5
RUNS_PER_CANDIDATE = (10, 20, 40, 80, 160, 320)
SMALL_INDEX = 1                 # exploratory small-budget point: mu x N x 20
COMPARATORS = ("B1", "B2", "B3", "C1")
ALL_ARMS = ("B1", "B2", "B3", "C1", "M")
ALPHA = 0.025
POWER = 0.80
DELTA_EFFECT = 0.010
SIGMA_PLAN = 0.0778             # 1.5 x 0.051849 (largest committed paired AUC SD), section 6
N_MIN, N_MAX = 100, 1000
GO_R, KILL_R = 0.30, 0.10

ASLIB_COMMIT = "551b22beef8df17de59286b4822ef720e0aa4d6f"
ASLIB_URL = f"https://raw.githubusercontent.com/coseal/aslib_data/{ASLIB_COMMIT}"
ASLIB_FILES = {  # scenario -> {file: (sha256, bytes)}
    "CSP-2010": {"algorithm_runs.arff": ("7652ca48c087a252ae8ce2cb2b1fa67b42fc0557e752f9a4902b3da84ad043a2", 247924),
                 "description.txt": ("16c3ecf475085418fb1a2f21168e8cfacc843ad05b48c7736eac2735f93c36ad", 4864)},
    "GLUHACK-2018": {"algorithm_runs.arff": ("a0324b46fd0495a88c16e347052182ddcb7b6db83caaaedaaa05bfae85455269", 187498),
                     "description.txt": ("e2b4c302f2d3b081c87c45561fedbbf27e6127e855a7b6fa0acb88faf0e01347", 3090)},
    "SAT03-16_INDU": {"algorithm_runs.arff": ("feb701ba4f1391d0dbdbaf23fba69aecc3a01797cc6832ab9661b2e72e19ae4e", 2146289),
                      "description.txt": ("01cd6c0e7fe76700333fc767aba63b8141946cbee63d4dfab9402e9d5e2cdadd", 38848)},
    "SAT11-HAND": {"algorithm_runs.arff": ("8bdbd305e8f7c6bb337c546cff67a99a0dcbcae7ed95b2247808e375af1a7f8c", 471208),
                   "description.txt": ("0e23dc6b70a69caac52b4bd1ff4746ea0dae2e9e52068cce70ff79029641a2f1", 7208)},
    "SAT11-INDU": {"algorithm_runs.arff": ("a5314349ce73459193d9bc87abb56a14a5b2287b8c90f4333f1c163c8b4af377", 619727),
                   "description.txt": ("42e6cb2f15138664699574d0fc6b092ea349937aba449b7611a8d50c3dbd6419", 7505)},
    "SAT11-RAND": {"algorithm_runs.arff": ("9f2c37f952f108d9ac3b1627413afabb744d4754883f0f83e66a8cba1e19470f", 630092),
                   "description.txt": ("5db852e2d725d2700cc182224ed57ba9ab4b037de433080c4589f2648f5916f6", 6836)},
    "SAT16-MAIN": {"algorithm_runs.arff": ("3893c5eff7515ee3223620ab8653f1b3fa6c6862b98cba63d6bf99d9203baae4", 415307),
                   "description.txt": ("4ec88cb9812f91048f971529dd39cfce182f7ce1da301234df0d98bbb80bdad7", 4307)},
    "SAT18-EXP": {"algorithm_runs.arff": ("247f836b5f85f5104d9279731a4b506db985cddbc05723f26543b202d1ab4e07", 899569),
                  "description.txt": ("69dbbe46e69b51a344d5c79ee438071fe1de8f9b846437160403a1b9c812af39", 5189)},
    "SAT20-MAIN": {"algorithm_runs.arff": ("0acfc06c0886d0ceab9eb21823fdf87bdad77af867a9a9481eae35b1285b395e", 1970699),
                   "description.txt": ("42433c7119304669fcc598c46fdd2a3d90355548324a333f47331b660c62fd72", 13700)},
}
SAT2023_CSV_SHA = "e8942e0b20002b4a055feda991deb17ebab5012fa6d8e5ce59b07ffdf3f7f55e"
CANDIDATES = ["sat2023", "sat2024"] + [f"aslib:{s}" for s in ASLIB_FILES]   # fixed order (section 2)


class LayoutError(Exception):
    pass


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_head() -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1))


# ---------------------------------------------------------------- loaders (section 2)
def aslib_path(scen: str, name: str) -> Path:
    return REPO / "data" / "aslib" / scen / name


def aslib_fetch(scen: str) -> None:
    import urllib.request
    for name, (sha, _) in ASLIB_FILES[scen].items():
        p = aslib_path(scen, name)
        if p.exists() and sha256_bytes(p.read_bytes()) == sha:
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(name + ".partial")
        urllib.request.urlretrieve(f"{ASLIB_URL}/{scen}/{name}", tmp)
        if sha256_bytes(tmp.read_bytes()) != sha:
            tmp.unlink(missing_ok=True)
            raise LayoutError(f"SHA-256 mismatch {scen}/{name}")
        tmp.replace(p)


def aslib_matrix_from_rows(attrs, rows):
    """Section 2 ASlib rule: repetition 1 only; column 4 is the performance column (runtime or PAR10);
    runstatus ok with value <= 5000 -> that runtime; anything else -> 10000 (censored at 5000).
    Solvers in ASCII order; instances in first-appearance order. Missing / duplicate cells -> LayoutError."""
    if attrs[:3] != ["instance_id", "repetition", "algorithm"] or attrs[4] != "runstatus" or len(attrs) != 5:
        raise LayoutError(f"unexpected attributes {attrs}")
    rows = [r for r in rows if r[1] == "1"]
    ids, seen = [], set()
    for r in rows:
        if r[0] not in seen:
            seen.add(r[0]); ids.append(r[0])
    solvers = sorted({r[2] for r in rows})
    ri = {x: k for k, x in enumerate(ids)}; ci = {a: k for k, a in enumerate(solvers)}
    M = np.full((len(ids), len(solvers)), np.nan)
    for r in rows:
        i, j = ri[r[0]], ci[r[2]]
        if not np.isnan(M[i, j]):
            raise LayoutError(f"duplicate cell {r[0]} {r[2]}")
        ok = r[4] == "ok" and r[3] != "?" and float(r[3]) <= T
        M[i, j] = float(r[3]) if ok else STORED_UNSOLVED
    if np.isnan(M).any():
        raise LayoutError(f"{int(np.isnan(M).sum())} missing cells")
    return ids, M, solvers


_LOADED: dict = {}


def load(ds: str):
    """(instance ids, full matrix n x N with 10000 = not solved within 5000 s, solver names)."""
    if ds in _LOADED:
        return _LOADED[ds]
    if ds == "sat2023":
        import pandas as pd
        from ic046 import data
        import run_study
        p = data.DEFAULT_CSV
        if sha256_bytes((REPO / "data" / "sc2023-detailed-results.zip").read_bytes()) != run_study.ZIP_SHA:
            raise LayoutError("SAT 2023 zip SHA-256 mismatch")
        if sha256_bytes(p.read_bytes()) != SAT2023_CSV_SHA:
            raise LayoutError("SAT 2023 CSV SHA-256 mismatch")
        df = pd.read_csv(p)
        solvers = data.solver_names()
        ids, M = list(df["hash"]), df[solvers].to_numpy(float)
    elif ds == "sat2024":
        import protocol2
        if sha256_bytes(protocol2.main_csv_bytes()) != protocol2.MAIN_SHA:     # fetch() checks the zip
            raise LayoutError("SAT 2024 detailed_main.csv SHA-256 mismatch")
        df = protocol2.raw_frame()
        solvers = list(protocol2.SOLVERS)
        ids, M = list(df["hash"]), df[solvers].to_numpy(float)
    elif ds.startswith("aslib:"):
        import protocol3
        scen = ds.split(":", 1)[1]
        aslib_fetch(scen)
        attrs, rows = protocol3.parse_arff(aslib_path(scen, "algorithm_runs.arff").read_text(encoding="utf-8"))
        ids, M, solvers = aslib_matrix_from_rows(attrs, rows)
        if f"algorithm_cutoff_time: 5000" not in aslib_path(scen, "description.txt").read_text():
            raise LayoutError("cutoff is not 5000 s")
    else:
        raise KeyError(ds)
    if np.isnan(M).any():
        raise LayoutError("missing cells")
    if (((M >= T) & (M != STORED_UNSOLVED)) | (M < 0)).any():
        raise LayoutError("value in [5000, 10000), above 10000 or negative")
    if len(set(ids)) != len(ids):
        raise LayoutError("duplicate instance ids")
    _LOADED[ds] = (ids, M, solvers)
    return _LOADED[ds]


# ---------------------------------------------------------------- splits (sections 3, 5)
def salted_order(ids, salt: str) -> list[int]:
    return sorted(range(len(ids)), key=lambda k: hashlib.sha256((ids[k] + salt).encode("utf-8")).hexdigest())


def gate_half(ids) -> list[int]:
    o = salted_order(ids, GATE_SALT)
    return o[: len(ids) // 2]


def seed_split(ids, s: int) -> tuple[list[int], list[int]]:
    o = salted_order(ids, f"{SEED_SALT}{s}")
    n = len(ids) // 2
    return o[:n], o[n:]


# ---------------------------------------------------------------- gate (section 3)
def h_from_means(mu: np.ndarray) -> float:
    """mu: (N, m). h = min_u MR(argmax_i mu_i(u)) - min_i MR_i (lowest index on ties);
    the PREREG section 7 definition applied to a given matrix."""
    mr = minimax_regret_values(mu)
    best = [int(np.argmax(mu[:, u])) for u in range(mu.shape[1])]
    return float(min(mr[b] for b in best) - mr[int(np.argmin(mr))])


def boot_seed(ds: str) -> int:
    return int(hashlib.sha256((BOOT_SALT + ":" + ds).encode()).hexdigest()[:16], 16)


def gate_values(M_half: np.ndarray, ds: str, n_boot: int = B_BOOT) -> dict:
    fam = default_family()
    um = utility_matrix(fam, M_half)                     # (m, n, N)
    h0 = h_from_means(um.mean(axis=1).T)
    rng = np.random.default_rng(boot_seed(ds))
    n = M_half.shape[0]
    hb = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        hb[b] = h_from_means(um[:, idx, :].mean(axis=1).T)
    p = float((hb >= H_BAR).mean())
    return {"n_gate_instances": int(n), "h_point": h0, "boot_median": float(np.median(hb)),
            "boot_q05": float(np.quantile(hb, 0.05)), "boot_q95": float(np.quantile(hb, 0.95)),
            "boot_P_h_ge_bar": p, "boot_P_h_eq_0": float((hb == 0).mean()), "eligible": bool(p >= P_ELIGIBLE)}


# ---------------------------------------------------------------- seeds (section 6)
def seed_count(k: int) -> dict:
    if k < 1:
        return {"K": k, "n": 0}
    za = float(stats.norm.ppf(1 - ALPHA / k)); zb = float(stats.norm.ppf(POWER))
    raw = ((za + zb) * SIGMA_PLAN / DELTA_EFFECT) ** 2
    n = int(min(N_MAX, max(N_MIN, math.ceil(raw))))
    return {"K": k, "z_alpha_over_K": za, "z_power": zb, "sigma_plan": SIGMA_PLAN, "delta": DELTA_EFFECT,
            "n_formula": raw, "n_min": N_MIN, "n_max": N_MAX, "n": n, "capped": raw > N_MAX}


# ---------------------------------------------------------------- arms (section 5)
def auc(vals) -> float:
    """Trapezoid over the 6 grid points, equally spaced in log2(budget), divided by the width (5)."""
    v = np.asarray(vals, float)
    return float((0.5 * v[0] + v[1:-1].sum() + 0.5 * v[-1]) / (len(v) - 1))


def cpu_grid(mu: float, n_cand: int) -> list[float]:
    return [mu * (n_cand * r) for r in RUNS_PER_CANDIDATE]


def run_seed(args):
    ds, s = args
    ids, M, _ = load(ds)
    tr_i, ho_i = seed_split(ids, s)
    train, held = M[tr_i], M[ho_i]
    N = M.shape[1]
    mr = evaluate.max_regret(held)
    mu = budget.mean_capped_runtime(train)
    grid = cpu_grid(mu, N)
    floor = float(mr[evaluate.full_data_minimax_solver(train)])
    rec = {"dataset": ds, "seed": s, "mu_s": mu, "grid_s": grid, "floor": floor, "arms": {}}
    for a in ALL_ARMS:
        res = arms.ARMS[a](train, s, grid[-1], budget_unit="cpu_seconds", checkpoints=grid[:-1])
        snaps = [res.snapshots[float(b)] for b in grid]
        reg = [float(mr[c]) for c, _, _ in snaps]
        rec["arms"][a] = {"choice": [int(c) for c, _, _ in snaps], "n_runs": [int(n) for _, n, _ in snaps],
                          "cpu_seconds": [float(x) for _, _, x in snaps], "regret": reg, "auc": auc(reg)}
    return rec


# ---------------------------------------------------------------- decision (sections 8-9)
def holm(pvals: dict, alpha: float = ALPHA) -> dict:
    """Holm step-down; returns adjusted p-values and rejections (ties in p: candidate-list order)."""
    keys = sorted(pvals, key=lambda k: (pvals[k], CANDIDATES.index(k) if k in CANDIDATES else 0))
    m = len(keys); adj, run, rej, stop = {}, 0.0, {}, False
    for j, k in enumerate(keys):
        run = max(run, min(1.0, (m - j) * pvals[k]))
        adj[k] = run
        if not stop and pvals[k] <= alpha / (m - j):
            rej[k] = True
        else:
            stop = True; rej[k] = False
    return {"adjusted": adj, "reject": rej}


def dataset_stats(recs: list[dict]) -> dict:
    recs = sorted(recs, key=lambda r: r["seed"])
    A = {a: np.array([r["arms"][a]["auc"] for r in recs]) for a in ALL_ARMS}
    fl = np.array([r["floor"] for r in recs])
    means = {a: float(A[a].mean()) for a in ALL_ARMS}
    ses = {a: float(A[a].std(ddof=1) / math.sqrt(len(recs))) for a in ALL_ARMS}
    best = min(COMPARATORS, key=lambda a: (means[a], COMPARATORS.index(a)))
    d = A[best] - A["M"]
    n = len(d); D = float(d.mean()); sd = float(d.std(ddof=1)); se = sd / math.sqrt(n)
    tstat = D / se if se > 0 else (math.inf if D > 0 else (-math.inf if D < 0 else 0.0))
    p = float(stats.t.sf(tstat, n - 1)) if math.isfinite(tstat) else (0.0 if tstat > 0 else 1.0)
    reducible = means[best] - float(fl.mean())
    r = D / reducible if reducible > 0 else None
    return {"n_seeds": n, "auc_mean": means, "auc_se": ses, "floor_mean": float(fl.mean()), "best_comparator": best,
            "D": D, "sd_d": sd, "SE_D": se, "t": tstat, "p_one_sided": p, "reducible": reducible, "r": r}


def dataset_outcome(significant: bool, r) -> str:
    if not significant:
        return "KILL"
    if r is None:
        return "INCONCLUSIVE"
    if r >= GO_R:
        return "GO"
    if r < KILL_R:
        return "KILL"
    return "INCONCLUSIVE"


def overall(outcomes: dict) -> str:
    if not outcomes:
        return "INCONCLUSIVE (no eligible dataset)"
    v = list(outcomes.values())
    if "GO" in v:
        return "GO"
    if all(x == "KILL" for x in v):
        return "KILL"
    return "INCONCLUSIVE"


# ---------------------------------------------------------------- guards
def ic046_identical() -> bool:
    r = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", IC046_PIN, "--", "ic046"])
    u = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "ic046"], capture_output=True, text=True)
    return r.returncode == 0 and u.stdout.strip() == ""


def protected_unchanged() -> dict:
    out = {}
    for p in PROTECTED:
        r = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", PROTECTED_BASE, "--", p])
        u = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", p], capture_output=True, text=True)
        out[p] = r.returncode == 0 and u.stdout.strip() == ""
    return out


def require_frozen(need_validity=True):
    if not PREREG_HASH.exists():
        raise SystemExit("PROTOCOL4_PREREG.md is not frozen (no PROTOCOL4_PREREG.githash): refusing")
    h = PREREG_HASH.read_text().strip()
    if subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", h, "--", "PROTOCOL4_PREREG.md"]).returncode != 0:
        raise SystemExit("PROTOCOL4_PREREG.md differs from its freeze commit: refusing")
    if need_validity and not json.loads((OUT / "validity.json").read_text())["validity_pass"]:
        raise SystemExit("validity failed: INVALID")


# ---------------------------------------------------------------- commands
def cmd_validity(a):
    require_frozen(need_validity=False)
    t0 = time.time()
    c = {"datasets": {}}
    for ds in CANDIDATES:
        e = {}
        try:
            if ds.startswith("aslib:"):
                scen = ds.split(":", 1)[1]
                aslib_fetch(scen)
                e["files"] = {n: sha256_bytes(aslib_path(scen, n).read_bytes()) for n in ASLIB_FILES[scen]}
            ids, M, sv = load(ds)
            e.update({"usable": True, "n_instances": len(ids), "N": len(sv), "solvers": sv,
                      "censored_cells": int((M == STORED_UNSOLVED).sum()), "censored_fraction": float((M == STORED_UNSOLVED).mean()),
                      "max_uncensored_s": float(M[M != STORED_UNSOLVED].max()) if (M != STORED_UNSOLVED).any() else None,
                      "gate_half_size": len(gate_half(ids)), "seed_split_sizes": [len(x) for x in seed_split(ids, 0)]})
        except LayoutError as ex:
            e.update({"usable": False, "reason": str(ex)})
        c["datasets"][ds] = e
    c["stored_10000_censored_all_captimes"] = all(not capped_sample(STORED_UNSOLVED, k)[1] for k in arms.CAPTIME_SCHEDULE)
    c["ic046_identical_to_pin"] = ic046_identical()
    c["protected_files_unchanged"] = protected_unchanged()
    pt = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q"], cwd=REPO, capture_output=True, text=True)
    c["pytest"] = pt.stdout.strip().splitlines()[-1]; c["pytest_ok"] = pt.returncode == 0
    import protocol2, protocol3
    c["sat2023_reproduction_all_equal"] = protocol2.sat2023_reproduction()["all_equal"]
    c["protocol2_headroom_reproduction_all_equal"] = protocol3.protocol2_reproduction()["all_equal"]
    rec3 = json.loads((REPO / "results" / "protocol3" / "headroom.json").read_text())
    now3 = json.loads(json.dumps(protocol3.headroom()))
    c["protocol3_headroom_reproduction_all_equal"] = all(rec3[k] == now3.get(k) for k in rec3 if k != "code_commit")
    c["validity_pass"] = bool(c["stored_10000_censored_all_captimes"] and c["ic046_identical_to_pin"]
                              and all(c["protected_files_unchanged"].values()) and c["pytest_ok"]
                              and c["sat2023_reproduction_all_equal"] and c["protocol2_headroom_reproduction_all_equal"]
                              and c["protocol3_headroom_reproduction_all_equal"])
    c["note"] = "Data descriptions only; no headroom, regret or arm value of Protocol 4 computed."
    c["code_commit"] = git_head(); c["wall_seconds"] = time.time() - t0
    write_json(OUT / "validity.json", c)
    L = ["# Protocol 4 section 7 validity checks", "", f"Outcome: **{'PASS' if c['validity_pass'] else 'FAIL (INVALID)'}**. Code commit `{c['code_commit']}`.", "",
         "| Dataset | Usable | Instances | N | Censored cells (fraction) | Max uncensored (s) | Gate half | Seed split (train/held-out) |", "|---|---|---|---|---|---|---|---|"]
    for ds, e in c["datasets"].items():
        if e["usable"]:
            L.append(f"| {ds} | yes | {e['n_instances']} | {e['N']} | {e['censored_cells']} ({e['censored_fraction']:.4f}) | {e['max_uncensored_s']} | {e['gate_half_size']} | {e['seed_split_sizes'][0]}/{e['seed_split_sizes'][1]} |")
        else:
            L.append(f"| {ds} | **no**: {e['reason']} | | | | | | |")
    L += ["", f"- Stored 10000 censored at every captime: {c['stored_10000_censored_all_captimes']}",
          f"- `ic046/` identical to `{IC046_PIN}`: {c['ic046_identical_to_pin']}",
          f"- Earlier preregistrations, results, splits and tools unchanged from `{PROTECTED_BASE}`: {all(c['protected_files_unchanged'].values())}",
          f"- Test suite: `{c['pytest']}`",
          f"- SAT 2023 / Protocol 2 / Protocol 3 recorded values reproduced exactly: {c['sat2023_reproduction_all_equal']} / {c['protocol2_headroom_reproduction_all_equal']} / {c['protocol3_headroom_reproduction_all_equal']}", ""]
    (OUT / "VALIDITY.md").write_text("\n".join(L))
    print(json.dumps({"validity_pass": c["validity_pass"], "pytest": c["pytest"],
                      "unusable": [d for d, e in c["datasets"].items() if not e["usable"]]}))


def cmd_gate(a):
    require_frozen()
    v = json.loads((OUT / "validity.json").read_text())
    out = {"rule": f"eligible iff share of {B_BOOT} instance bootstraps of the gate half with h >= {H_BAR} is >= {P_ELIGIBLE}",
           "datasets": {}, "code_commit": git_head()}
    for ds in CANDIDATES:
        if not v["datasets"][ds]["usable"]:
            out["datasets"][ds] = {"usable": False, "eligible": False}
            continue
        ids, M, _ = load(ds)
        g = gate_values(M[gate_half(ids)], ds)
        g["usable"] = True
        out["datasets"][ds] = g
    out["eligible"] = [d for d in CANDIDATES if out["datasets"][d]["eligible"]]
    out["seed_count"] = seed_count(len(out["eligible"]))
    if not out["eligible"]:
        out["protocol_outcome"] = "INCONCLUSIVE (no eligible dataset)"
    write_json(OUT / "gate.json", out)
    L = ["# Protocol 4 section 3 eligibility gate (train-only gate halves)", "",
         f"Rule: {out['rule']}. Gate half: first floor(n/2) instances by SHA-256(id + \"{GATE_SALT}\"). Code commit `{out['code_commit']}`.", "",
         "| Dataset | Gate n | h (gate half) | Bootstrap median | 5% / 95% | P(h >= 0.0154) | P(h = 0) | Eligible |", "|---|---|---|---|---|---|---|---|"]
    for ds, g in out["datasets"].items():
        if not g["usable"]:
            L.append(f"| {ds} | not usable | | | | | | no |"); continue
        L.append(f"| {ds} | {g['n_gate_instances']} | {g['h_point']:.6f} | {g['boot_median']:.6f} | {g['boot_q05']:.6f} / {g['boot_q95']:.6f} | {g['boot_P_h_ge_bar']:.4f} | {g['boot_P_h_eq_0']:.4f} | {'**yes**' if g['eligible'] else 'no'} |")
    L += ["", f"Eligible datasets: {', '.join(out['eligible']) if out['eligible'] else 'none'}.", ""]
    if not out["eligible"]:
        L += ["**Protocol 4 outcome: INCONCLUSIVE (no eligible dataset).** By section 3 no arm is run and the protocol stops here.", ""]
    else:
        sc = out["seed_count"]
        L += [f"Seed count (section 6): K = {sc['K']}, n = ceil(((z_(1-0.025/K) + z_0.80) x {SIGMA_PLAN} / {DELTA_EFFECT})^2) = {sc['n_formula']:.1f} -> n = {sc['n']} (bounds [{N_MIN}, {N_MAX}]).", ""]
    (OUT / "GATE.md").write_text("\n".join(L))
    print(json.dumps({"eligible": out["eligible"], "seed_count": out["seed_count"],
                      "P": {d: g.get("boot_P_h_ge_bar") for d, g in out["datasets"].items()}}))


def cmd_arms(a):
    require_frozen()
    g = json.loads((OUT / "gate.json").read_text())
    if not g["eligible"]:
        raise SystemExit("no eligible dataset: INCONCLUSIVE (no eligible dataset); no arm is run")
    n = g["seed_count"]["n"]
    t0 = time.time()
    jobs = [(ds, s) for ds in g["eligible"] for s in range(n)]
    with ProcessPoolExecutor(a.workers) as ex:
        recs = list(ex.map(run_seed, jobs, chunksize=4))
    write_json(OUT / "arms.json", {"code_commit": git_head(), "n_seeds": n, "eligible": g["eligible"],
                                   "wall_seconds": time.time() - t0, "records": recs})
    print("arms done", len(recs), time.time() - t0)


def cmd_decide(a):
    require_frozen()
    g = json.loads((OUT / "gate.json").read_text())
    A = json.loads((OUT / "arms.json").read_text())
    per = {ds: dataset_stats([r for r in A["records"] if r["dataset"] == ds]) for ds in g["eligible"]}
    h = holm({ds: per[ds]["p_one_sided"] for ds in per})
    outc = {}
    for ds in per:
        per[ds]["p_holm"] = h["adjusted"][ds]; per[ds]["holm_significant"] = h["reject"][ds]
        outc[ds] = per[ds]["outcome"] = dataset_outcome(h["reject"][ds], per[ds]["r"])
        recs = sorted((r for r in A["records"] if r["dataset"] == ds), key=lambda r: r["seed"])
        per[ds]["exploratory_small_budget_mean"] = {x: float(np.mean([r["arms"][x]["regret"][SMALL_INDEX] for r in recs])) for x in ALL_ARMS}
        per[ds]["exploratory_per_budget_mean"] = {x: [float(np.mean([r["arms"][x]["regret"][j] for r in recs])) for j in range(6)] for x in ALL_ARMS}
    dec = overall(outc)
    out = {"code_commit": git_head(), "arms_code_commit": A["code_commit"], "per_dataset": per, "decision": dec}
    write_json(OUT / "decision.json", out)
    L = ["# Protocol 4 decision (sections 8-9)", "", f"Code commit `{out['code_commit']}`; arm records from `{A['code_commit']}`; seeds per dataset {A['n_seeds']}.", "",
         f"**Decision: {dec}**", ""]
    for ds, p in per.items():
        L += [f"## {ds}", "", "| Arm | AUC mean | SE |", "|---|---|---|"]
        L += [f"| {x} | {p['auc_mean'][x]:.6f} | {p['auc_se'][x]:.6f} |" for x in ALL_ARMS]
        rr = "undefined (reducible <= 0)" if p["r"] is None else f"{p['r']:.4f}"
        L += ["", f"- Floor (held-out regret of the train-minimax solver), mean {p['floor_mean']:.6f}; best comparator {p['best_comparator']}; reducible {p['reducible']:.6f}",
              f"- D = {p['D']:.6f}, SE_D = {p['SE_D']:.6f}, t = {p['t']:.4f}, one-sided p = {p['p_one_sided']:.3g}, Holm p = {p['p_holm']:.3g}, Holm-significant at 0.025: {p['holm_significant']}",
              f"- r = {rr}; dataset outcome **{p['outcome']}**",
              f"- Exploratory small-budget point (mu x N x 20) means: " + ", ".join(f"{x} {v:.4f}" for x, v in p["exploratory_small_budget_mean"].items()), ""]
    (OUT / "DECISION.md").write_text("\n".join(L))
    if dec == "KILL":
        txt = ["# IC046 failure report (Protocol 4)", "", "The pre-registered decision rule of PROTOCOL4_PREREG.md gives **KILL**.", ""]
        for ds, p in per.items():
            txt.append(f"- {ds}: best comparator {p['best_comparator']}; AUC M {p['auc_mean']['M']:.6f} vs {p['auc_mean'][p['best_comparator']]:.6f}; D = {p['D']:.6f}; one-sided p = {p['p_one_sided']:.3g} (Holm {p['p_holm']:.3g}); r = {p['r']}; outcome {p['outcome']}.")
        txt += ["", "In plain words: on every eligible dataset, MMR-COUP did not reduce the area under the held-out worst-case-regret curve significantly and by the pre-registered margin relative to the best of B1, B2, B3 and C1. The claim under test is not supported. Details: `results/protocol4/DECISION.md`.", ""]
        (OUT / "FAILURE_REPORT.md").write_text("\n".join(txt))
    print(json.dumps({"decision": dec, "per": {d: {k: per[d][k] for k in ("best_comparator", "D", "SE_D", "p_one_sided", "p_holm", "r", "outcome")} for d in per}}, default=str))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("validity", "gate", "arms", "decide"))
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    {"validity": cmd_validity, "gate": cmd_gate, "arms": cmd_arms, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    main()
