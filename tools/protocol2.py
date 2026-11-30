#!/usr/bin/env python3
"""IC046 Protocol 2 (PROTOCOL2_PREREG.md, frozen): SAT Competition 2024 main track.

Subcommands, in order:
  split        write split/protocol2_sat2024_split.json from the section 3 rule
  validity     section 6 checks; records mu, grid and B (data descriptions)
  headroom     section 7 headroom gate on the held-out matrix
  primary      section 8 metric for B1, B2, B3, M and the section 9 decision at B
  exploratory  section 10: C1, C2 on the CPU-seconds grid; equal-runs grid (EXPLORATORY)

ic046/ is used unchanged. The section 9 decision uses tools/run_study.py `decide`
unchanged. Grid: mu x 14 x {10, ..., 320} (ic046.budget.cpu_grid is not used; it is
written for N = 42). Raw files are fetched into the gitignored data/ and never committed.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from ic046 import arms, budget, evaluate  # noqa: E402
from ic046.sampler import capped_sample  # noqa: E402
from ic046.utilities import default_family  # noqa: E402
import run_study  # noqa: E402  (decision rule and table helpers, used unchanged)

URL = "https://satcompetition.github.io/2024/downloads/detailed_results.zip"
ZIP_PATH = REPO / "data" / "sc2024-detailed_results.zip"
ZIP_SHA = "dfdf1d515fc95e95d3b76f907a2ce67932af1f8905f90c3dd7f743ea6c2b751a"
ZIP_BYTES = 86068
MAIN = "detailed_main.csv"
MAIN_SHA = "a00f623691e3aa4e10adc85ee0d15b63fbaa25a3cef9c5787d81650ea9d821c6"
MAIN_BYTES = 60069
SOLVERS = ["AMSAT", "AMSAT_RGC", "BreakID-Kissat", "CaDiCaL", "Cadical_ESA", "IsaSAT", "Kissat_MAB-DC",
           "Kissat_MAB_Binary", "Kissat_MAB_ESA", "hCaD-bva", "hCaD-pbva", "hKis-bva", "hKis-pbva", "kissat-sc2024"]
N = 14
RUNS_PER_CANDIDATE = (10, 20, 40, 80, 160, 320)
PRIMARY_INDEX = 3
SPLIT_PATH = REPO / "split" / "protocol2_sat2024_split.json"
OUT = REPO / "results" / "protocol2"
IC046_PIN = "b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4"
SEEDS = list(range(100))
RULE_ARMS = ("B1", "B2", "B3", "M")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_head() -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1))


# --------------------------------------------------------------------------- data
def fetch(path: Path = ZIP_PATH, url: str = URL) -> Path:
    """Download the zip by URL unless a copy with the recorded SHA-256 is present;
    refuse a mismatching download."""
    if path.exists() and sha256_bytes(path.read_bytes()) == ZIP_SHA:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".zip.partial")
    urllib.request.urlretrieve(url, tmp)
    digest = sha256_bytes(tmp.read_bytes())
    if digest != ZIP_SHA:
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"SHA-256 mismatch: {digest} != {ZIP_SHA}")
    tmp.replace(path)
    return path


def main_csv_bytes() -> bytes:
    with zipfile.ZipFile(fetch()) as z:
        return z.read(MAIN)


def raw_frame() -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(main_csv_bytes()))


def split_rule(hashes) -> tuple[list[str], list[str]]:
    order = sorted(hashes, key=lambda h: hashlib.sha256((h + "ic046").encode("utf-8")).hexdigest())
    return order[:200], order[200:]


def load_split() -> tuple[list[str], list[str]]:
    d = json.loads(SPLIT_PATH.read_text())
    return d["train_hashes"], d["heldout_hashes"]


_MATS: dict = {}


def matrices() -> tuple[np.ndarray, np.ndarray]:
    """(train, heldout) matrices, rows in split-file order, columns = SOLVERS (CSV order)."""
    if "m" not in _MATS:
        df = raw_frame().set_index("hash")
        tr_h, ho_h = load_split()
        _MATS["m"] = (df.loc[tr_h, SOLVERS].to_numpy(float), df.loc[ho_h, SOLVERS].to_numpy(float))
    return _MATS["m"]


def cpu_grid(mu: float) -> list[float]:
    """mu x 14 x {10, ..., 320} = mu x {140, 280, 560, 1120, 2240, 4480} (integer run counts
    first, so grid[3] is exactly mu x 1120)."""
    return [mu * (N * r) for r in RUNS_PER_CANDIDATE]


# --------------------------------------------------------------------------- split
def cmd_split(a):
    df = raw_frame()
    tr, ho = split_rule(list(df["hash"]))
    write_json(SPLIT_PATH, {"rule": "sort instance hashes by SHA-256(instance_hash + 'ic046') hex digest (UTF-8, ascending); first 200 train, last 200 held-out (PROTOCOL2_PREREG.md section 3)",
                            "dataset": "SAT Competition 2024 main track, detailed_main.csv",
                            "train_hashes": tr, "heldout_hashes": ho})
    print("split written", len(tr), len(ho))


# --------------------------------------------------------------------------- section 6
SAT2023_TIME_VARYING = ("pytest", "pytest_returncode", "code_commit", "wall_seconds")


def sat2023_validity_fields() -> dict:
    """The SAT 2023 validity values, computed as tools/run_study.py cmd_validity computes them
    (default loader), without the time-varying fields."""
    from ic046 import data
    from ic046.sampler import capped_sample as cs
    zsha = sha256_bytes((REPO / "data" / "sc2023-detailed-results.zip").read_bytes())
    df = pd.read_csv(data.DEFAULT_CSV)
    solvers = data.solver_names()
    M = df[solvers].to_numpy(float)
    tr, ho, _ = data.load_matrices()
    mu = budget.mean_capped_runtime(tr)
    grid = budget.cpu_grid(mu)
    B = budget.primary_cpu_budget(mu)
    c = {"zip_sha256": zsha, "zip_sha256_ok": zsha == run_study.ZIP_SHA,
         "rows": int(df.shape[0]), "solver_columns": len(solvers), "shape_ok": M.shape == (400, 42),
         "missing_cells": int(np.isnan(M).sum()), "n_stored_10000": int((M == 10000).sum()),
         "max_below_10000": float(M[M != 10000].max()),
         "no_value_in_[5000,10000)": bool(not ((M >= 5000) & (M != 10000)).any()),
         "stored_10000_censored_by_sampler": all(not cs(10000.0, k)[1] for k in (100, 1000, 5000)),
         "stored_10000_utility_zero": bool(np.all(evaluate.expected_utilities(np.array([[10000.0]]))[0] == 0)),
         "train_heldout_shapes": [list(tr.shape), list(ho.shape)],
         "mu_s": mu, "primary_budget_s": B, "cpu_grid_s": list(grid),
         "mu_expected": 2617.4310278813095, "primary_expected": 8794568.2536812}
    c["mu_ok"] = mu == c["mu_expected"]
    c["primary_ok"] = B == c["primary_expected"]
    c["grid_rule_ok"] = list(grid) == [mu * 42 * r for r in (10, 20, 40, 80, 160, 320)] and grid[3] == B
    c["section8_pass"] = bool(c["zip_sha256_ok"] and c["shape_ok"] and c["missing_cells"] == 0
                              and c["no_value_in_[5000,10000)"] and c["stored_10000_censored_by_sampler"]
                              and c["stored_10000_utility_zero"] and c["mu_ok"] and c["primary_ok"] and c["grid_rule_ok"])
    return c


def sat2023_reproduction() -> dict:
    """Check 6.4: SAT 2023 validity values and headroom equal results/validity_sat2023.json and
    results/headroom.json exactly (time-varying fields excluded)."""
    rec_v = json.loads((REPO / "results" / "validity_sat2023.json").read_text())
    rec_h = json.loads((REPO / "results" / "headroom.json").read_text())
    now_v = json.loads(json.dumps(sat2023_validity_fields()))
    now_h = json.loads(json.dumps(run_study.headroom("sat2023")))
    v_keys = [k for k in rec_v if k not in SAT2023_TIME_VARYING]
    h_keys = [k for k in rec_h if k != "code_commit"]
    v_ok = {k: rec_v[k] == now_v.get(k, None) for k in v_keys}
    h_ok = {k: rec_h[k] == now_h.get(k, None) for k in h_keys}
    keys_ok = set(v_keys) == set(now_v) and set(h_keys) == set(k for k in now_h if k != "code_commit")
    return {"validity_fields_equal": v_ok, "headroom_fields_equal": h_ok, "key_sets_equal": keys_ok,
            "excluded_time_varying_fields": list(SAT2023_TIME_VARYING),
            "all_equal": bool(keys_ok and all(v_ok.values()) and all(h_ok.values()))}


def ic046_identical() -> bool:
    r = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", IC046_PIN, "--", "ic046"])
    u = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "ic046"], capture_output=True, text=True)
    return r.returncode == 0 and u.stdout.strip() == ""


def cmd_validity(a):
    t0 = time.time()
    zb = fetch().read_bytes()
    cb = main_csv_bytes()
    df = raw_frame()
    c = {}
    c["zip_sha256"] = sha256_bytes(zb); c["zip_bytes"] = len(zb)
    c["main_csv_sha256"] = sha256_bytes(cb); c["main_csv_bytes"] = len(cb)
    c["zip_sha_ok"] = c["zip_sha256"] == ZIP_SHA and len(zb) == ZIP_BYTES
    c["main_sha_ok"] = c["main_csv_sha256"] == MAIN_SHA and len(cb) == MAIN_BYTES
    c["columns"] = list(df.columns)
    c["columns_ok"] = list(df.columns) == ["hash"] + SOLVERS + ["vresult"]
    M = df[SOLVERS].to_numpy(float)
    c["shape"] = list(M.shape); c["shape_ok"] = M.shape == (400, 14)
    c["unique_hashes"] = int(df["hash"].nunique())
    c["missing_cells"] = int(np.isnan(M).sum())
    c["n_stored_10000"] = int((M == 10000).sum())
    c["max_below_10000"] = float(M[M != 10000].max())
    c["values_in_[5000,10000)_or_above_10000"] = int((((M >= 5000) & (M != 10000)) | (M > 10000)).sum())
    c["stored_10000_censored_all_captimes"] = all(not capped_sample(10000.0, k)[1] for k in (100, 200, 400, 800, 1600, 3200, 5000))
    c["stored_10000_utility_zero"] = bool(np.all(evaluate.expected_utilities(np.array([[10000.0]]))[0] == 0))
    tr_h, ho_h = load_split()
    rtr, rho = split_rule(list(df["hash"]))
    c["split_reproduces"] = (tr_h == rtr and ho_h == rho)
    c["split_sizes"] = [len(tr_h), len(ho_h)]
    c["split_disjoint"] = not (set(tr_h) & set(ho_h)) and len(set(tr_h) | set(ho_h)) == 400
    c["ic046_identical_to_pin"] = ic046_identical()
    pt = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q"], cwd=REPO, capture_output=True, text=True)
    c["pytest"] = pt.stdout.strip().splitlines()[-1]; c["pytest_ok"] = pt.returncode == 0
    rep = sat2023_reproduction()
    c["sat2023_reproduction"] = rep
    tr, _ = matrices()
    mu = budget.mean_capped_runtime(tr)
    grid = cpu_grid(mu)
    B = mu * 1120
    c["mu_s"] = mu; c["cpu_grid_s"] = grid; c["primary_budget_s"] = grid[PRIMARY_INDEX]
    c["grid_ok"] = grid == [mu * (14 * r) for r in (10, 20, 40, 80, 160, 320)] and grid[PRIMARY_INDEX] == B
    c["note"] = "mu, grid and B are data descriptions of the train matrix, not results of the claim"
    c["section6_pass"] = bool(c["zip_sha_ok"] and c["main_sha_ok"] and c["columns_ok"] and c["shape_ok"]
                              and c["unique_hashes"] == 400 and c["missing_cells"] == 0
                              and c["values_in_[5000,10000)_or_above_10000"] == 0
                              and c["stored_10000_censored_all_captimes"] and c["stored_10000_utility_zero"]
                              and c["split_reproduces"] and c["split_sizes"] == [200, 200] and c["split_disjoint"]
                              and c["ic046_identical_to_pin"] and c["pytest_ok"] and rep["all_equal"] and c["grid_ok"])
    c["code_commit"] = git_head(); c["wall_seconds"] = time.time() - t0
    write_json(OUT / "validity.json", c)
    md = ["# Protocol 2 section 6 validity checks (SAT Competition 2024 main track)", "",
          f"Outcome: **{'PASS' if c['section6_pass'] else 'FAIL (INVALID)'}**. Code commit `{c['code_commit']}`.", "",
          f"1. Zip SHA-256 `{c['zip_sha256']}` ({c['zip_bytes']} B); `{MAIN}` SHA-256 `{c['main_csv_sha256']}` ({c['main_csv_bytes']} B): {c['zip_sha_ok'] and c['main_sha_ok']}. Columns hash + 14 solvers + vresult: {c['columns_ok']}. Cells {c['shape'][0]} x {c['shape'][1]}; unique hashes {c['unique_hashes']}; missing {c['missing_cells']}; stored 10000: {c['n_stored_10000']}; largest value below 10000: {c['max_below_10000']} s; values in [5000, 10000) or above 10000: {c['values_in_[5000,10000)_or_above_10000']}; stored 10000 censored at every captime and utility 0 under every u: {c['stored_10000_censored_all_captimes'] and c['stored_10000_utility_zero']}.",
          f"2. Split `split/protocol2_sat2024_split.json` reproduces from the section 3 rule: {c['split_reproduces']}; sizes {c['split_sizes']}; disjoint: {c['split_disjoint']}.",
          f"3. `ic046/` identical to `{IC046_PIN}`: {c['ic046_identical_to_pin']}; test suite: `{c['pytest']}`.",
          f"4. SAT 2023 validity and headroom values reproduced exactly with the default loader: {rep['all_equal']}.",
          f"5. mu = {mu!r} s (data description); grid = mu x 14 x {{10, 20, 40, 80, 160, 320}} = {', '.join(repr(g) for g in grid)} s; primary B = grid[3] = {grid[PRIMARY_INDEX]!r} s: {c['grid_ok']}.", ""]
    (OUT / "VALIDITY.md").write_text("\n".join(md))
    print(json.dumps({"section6_pass": c["section6_pass"], "mu": mu, "B": grid[PRIMARY_INDEX]}))


# --------------------------------------------------------------------------- section 7
def headroom() -> dict:
    _, held = matrices()
    fam = default_family()
    mr = evaluate.max_regret(held, fam)
    per_u = []
    for u in fam:
        i = evaluate.single_utility_best(held, u)
        per_u.append({"utility": u.name, "best_solver_index": i, "max_over_U_regret": float(mr[i])})
    lowest = min(p["max_over_U_regret"] for p in per_u)
    i_mm = evaluate.full_data_minimax_solver(held, fam)
    h = lowest - float(mr[i_mm])
    within = h < run_study.HEADROOM_NOISE
    return {"dataset": "sat2024", "per_u_best_fixed_solver": per_u,
            "lowest_max_over_U_regret_among_per_u_best": lowest,
            "full_data_minimax_solver_index": i_mm, "full_data_minimax_max_over_U_regret": float(mr[i_mm]),
            "max_over_U_regret_all_candidates": [float(x) for x in mr],
            "h": h, "noise_threshold": run_study.HEADROOM_NOISE, "h_within_noise": bool(within),
            "headroom_gate": "low headroom (INCONCLUSIVE; arm comparison exploratory)" if within else "passed"}


def cmd_headroom(a):
    v = json.loads((OUT / "validity.json").read_text())
    if not v["section6_pass"]:
        raise SystemExit("section 6 validity failed: INVALID; headroom not computed")
    out = headroom()
    out["code_commit"] = git_head()
    write_json(OUT / "headroom.json", out)
    md = ["# Protocol 2 section 7 headroom gate (SAT Competition 2024)", "",
          "Computed on the held-out matrix before any arm comparison.", "",
          "| Utility | Best fixed solver (index) | Its max-over-U regret |", "|---|---|---|"]
    md += [f"| {p['utility']} | {p['best_solver_index']} | {p['max_over_U_regret']:.6f} |" for p in out["per_u_best_fixed_solver"]]
    md += ["", f"- Lowest max-over-U regret among the per-u best fixed solvers: {out['lowest_max_over_U_regret_among_per_u_best']:.6f}",
           f"- Full-data minimax-regret solver (index {out['full_data_minimax_solver_index']}): max-over-U regret {out['full_data_minimax_max_over_U_regret']:.6f}",
           f"- h = {out['h']:.6f}; threshold 0.0154; within noise: {out['h_within_noise']}",
           f"- Headroom gate: **{out['headroom_gate']}**", ""]
    (OUT / "HEADROOM.md").write_text("\n".join(md))
    print(json.dumps({k: out[k] for k in ("lowest_max_over_U_regret_among_per_u_best", "full_data_minimax_solver_index", "full_data_minimax_max_over_U_regret", "h", "headroom_gate")}))


# --------------------------------------------------------------------------- arms
def _one(args):
    arm, seed, grid, unit = args
    train, held = matrices()
    mr = evaluate.max_regret(held)
    res = arms.ARMS[arm](train, seed, grid[-1], budget_unit=unit, checkpoints=grid[:-1])
    out = []
    for b in grid:
        choice, n_runs, cpu = res.snapshots[float(b)]
        out.append({"arm": arm, "seed": seed, "budget": float(b), "choice": int(choice), "n_runs": int(n_runs),
                    "cpu_seconds": float(cpu), "heldout_max_regret": float(mr[choice])})
    return out


def _check(args):
    arm, seed, b, grid, unit = args
    train, _ = matrices()
    one = arms.ARMS[arm](train, seed, grid[-1], budget_unit=unit, checkpoints=grid[:-1])
    solo_run = arms.ARMS[arm](train, seed, b, budget_unit=unit)
    return {"arm": arm, "seed": seed, "budget": float(b),
            "equal": one.snapshots[float(b)] == (solo_run.choice, solo_run.n_runs, solo_run.cpu_seconds)}


def run_arms(arm_list, grid, unit, workers):
    t0 = time.time()
    with ProcessPoolExecutor(workers) as ex:
        recs = [r for chunk in ex.map(_one, [(x, s, list(grid), unit) for x in arm_list for s in SEEDS]) for r in chunk]
        checks = list(ex.map(_check, [(x, s, b, list(grid), unit) for x in arm_list for s in (0, 1) for b in grid[:3]]))
    return recs, checks, time.time() - t0


def recompute_decision(recs, B, headroom_passed):
    """Independent recomputation from the records (no shared helper)."""
    def vals(arm):
        rows = sorted((r for r in recs if r["arm"] == arm and r["budget"] == float(B)), key=lambda r: r["seed"])
        assert [r["seed"] for r in rows] == SEEDS
        return np.array([r["heldout_max_regret"] for r in rows])
    v = {x: vals(x) for x in RULE_ARMS}
    means = {x: float(np.mean(v[x])) for x in ("B1", "B2", "B3")}
    best = [x for x in ("B1", "B2", "B3") if means[x] == min(means.values())]
    d = v[best[0]] - v["M"]
    D = float(np.mean(d)); se = float(np.std(d, ddof=1) / 10.0); r = D / means[best[0]]
    if not headroom_passed:
        word = "INCONCLUSIVE"
    elif r >= 0.30 and D >= 3 * se:
        word = "GO"
    elif r < 0.10 or D < 3 * se:
        word = "KILL"
    else:
        word = "INCONCLUSIVE"
    return {"means": means, "M_mean": float(np.mean(v["M"])), "best": best, "D": D, "SE_D": se, "r": r, "decision": word,
            "sd": {x: float(np.std(v[x], ddof=1)) for x in RULE_ARMS}}


def cmd_primary(a):
    hr = json.loads((OUT / "headroom.json").read_text())
    train, _ = matrices()
    mu = budget.mean_capped_runtime(train)
    grid = cpu_grid(mu)
    B = grid[PRIMARY_INDEX]
    recs, checks, wall = run_arms(RULE_ARMS, grid, "cpu_seconds", a.workers)
    summ, reg = run_study.table(recs, RULE_ARMS, grid)
    passed = hr["headroom_gate"] == "passed"
    dec = run_study.decide(summ, reg, grid, B, passed)
    cf = run_study.decide(summ, reg, grid, B, True)
    recheck = recompute_decision(recs, B, passed)
    agree = (recheck["decision"] == dec["decision"] and recheck["best"] == dec["best_baseline_arms"]
             and abs(recheck["D"] - dec["D"]) < 1e-12 and abs(recheck["SE_D"] - dec["SE_D"]) < 1e-12
             and abs(recheck["r"] - dec["r"]) < 1e-12)
    if not agree:
        raise SystemExit(f"independent recomputation disagrees: {recheck} vs {dec}")
    out = {"protocol": "PROTOCOL2_PREREG.md (SAT Competition 2024 main track)", "code_commit": git_head(),
           "seeds": SEEDS, "mu_s": mu, "cpu_grid_s": grid, "primary_budget_s": B,
           "headroom": {k: hr[k] for k in ("h", "h_within_noise", "headroom_gate")},
           "decision_at_B": dec, "independent_recomputation": recheck,
           "arm_comparison_status": "rule" if passed else "exploratory (low headroom)",
           "counterfactual_if_gate_passed_not_the_decision": {k: cf[k] for k in ("decision", "decision_reason")} if not passed else None,
           "summary_per_arm_grid": summ, "snapshot_checks_vs_independent_runs": checks, "wall_seconds": wall,
           "records": recs}
    write_json(OUT / "primary.json", out)
    j = PRIMARY_INDEX
    L = ["# Protocol 2 primary comparison (SAT Competition 2024 main track)", "",
         f"Code commit `{out['code_commit']}`. Seeds 0..99. Arms B1, B2, B3, M with ic046 defaults (sampling tie-break nmin, no epsilon target), N = 14. Metric: held-out max-over-U regret of the returned candidate. Budget: capped CPU-seconds; mu = {mu!r} s; primary B = {B!r} s.", "",
         f"Headroom gate (section 7): h = {hr['h']:.6f} ({hr['headroom_gate']}). Arm comparison status: {out['arm_comparison_status']}.", "",
         "## Decision at B (section 9)", "",
         "| Arm | Mean | SD | SE | Mean runs | Mean CPU-s |", "|---|---|---|---|---|---|"]
    for x in RULE_ARMS:
        s = summ[x][j]
        L.append(f"| {x} | {s['mean']:.6f} | {s['sd']:.6f} | {s['se']:.6f} | {s['mean_n_runs']:.1f} | {s['mean_cpu_seconds']:.1f} |")
    L += ["", f"- Best same-objective baseline: {', '.join(dec['best_baseline_arms'])} (mean {dec['best_baseline_mean']:.6f}); exact ties name all tied arms and use the common mean, per-seed values of the lowest-index tied arm.",
          f"- D = {dec['D']:.6f}; SE_D = {dec['SE_D']:.6f}; 3 x SE_D = {dec['three_SE_D']:.6f}; D inside noise: {dec['D_inside_noise']}.",
          f"- r = {dec['r']:.6f} ({dec['r_band']}).",
          f"- **Decision: {dec['decision']}** ({dec['decision_reason']})."]
    if not passed:
        L.append(f"- Counterfactual, not the decision: had the headroom gate passed, section 9 would give {cf['decision']} ({cf['decision_reason']}).")
    L.append(f"- Independent recomputation from the records agrees: {agree}.")
    L += ["", "## Section 8 metric over the grid (the decision uses only B)", "",
          "| Budget (CPU-s) | " + " | ".join(f"{x} mean (SE)" for x in RULE_ARMS) + " | " + " | ".join(f"{x} runs" for x in RULE_ARMS) + " |",
          "|---|" + "---|" * 8]
    for k, b in enumerate(grid):
        L.append(f"| {b:.1f}{' (B)' if k == j else ''} | " + " | ".join(f"{summ[x][k]['mean']:.4f} ({summ[x][k]['se']:.4f})" for x in RULE_ARMS)
                 + " | " + " | ".join(f"{summ[x][k]['mean_n_runs']:.0f}" for x in RULE_ARMS) + " |")
    L += ["", f"Checkpoint snapshots equal independent runs on the re-checked subset: {all(c['equal'] for c in checks)}.", ""]
    (OUT / "PRIMARY.md").write_text("\n".join(L))
    print(json.dumps({"decision": dec, "counterfactual": out["counterfactual_if_gate_passed_not_the_decision"], "wall": wall}, default=str))


def cmd_exploratory(a):
    train, _ = matrices()
    mu = budget.mean_capped_runtime(train)
    grid = cpu_grid(mu)
    out = {"label": "EXPLORATORY (PROTOCOL2_PREREG.md section 10); not part of the decision rule", "code_commit": git_head()}
    rc, cc, w1 = run_arms(("C1", "C2"), grid, "cpu_seconds", a.workers)
    out["context_arms_cpu_grid"] = {"grid_s": grid, "summary": run_study.table(rc, ("C1", "C2"), grid)[0], "checks": cc, "wall_seconds": w1}
    rgrid = [float(N * r) for r in RUNS_PER_CANDIDATE]
    allx = ("B1", "B2", "B3", "M", "C1", "C2")
    rr, cr, w2 = run_arms(allx, rgrid, "runs", a.workers)
    out["equal_runs_grid"] = {"grid_runs": rgrid, "summary": run_study.table(rr, allx, rgrid)[0], "checks": cr, "wall_seconds": w2}
    out["records_context_cpu"] = rc
    out["records_equal_runs"] = rr
    write_json(OUT / "exploratory.json", out)
    L = ["# EXPLORATORY results, Protocol 2 (SAT Competition 2024): not part of the decision rule", "",
         f"Every number here is exploratory. Code commit `{out['code_commit']}`; seeds 0..99; metric: held-out max-over-U regret.", "",
         "## C1, C2 on the capped-CPU-seconds grid (EXPLORATORY)", "",
         "| Budget (CPU-s) | C1 mean (SE) | C2 mean (SE) | C1 runs | C2 runs |", "|---|---|---|---|---|"]
    s = out["context_arms_cpu_grid"]["summary"]
    for k, b in enumerate(grid):
        L.append(f"| {b:.1f}{' (B)' if k == PRIMARY_INDEX else ''} | {s['C1'][k]['mean']:.4f} ({s['C1'][k]['se']:.4f}) | {s['C2'][k]['mean']:.4f} ({s['C2'][k]['se']:.4f}) | {s['C1'][k]['mean_n_runs']:.0f} | {s['C2'][k]['mean_n_runs']:.0f} |")
    L += ["", "## Equal-runs grid, all arms (EXPLORATORY)", "",
          "| Runs | " + " | ".join(f"{x} mean (SE)" for x in allx) + " | " + " | ".join(f"{x} CPU-s" for x in allx) + " |",
          "|---|" + "---|" * 12]
    s = out["equal_runs_grid"]["summary"]
    for k, b in enumerate(rgrid):
        L.append(f"| {int(b)} | " + " | ".join(f"{s[x][k]['mean']:.4f} ({s[x][k]['se']:.4f})" for x in allx) + " | "
                 + " | ".join(f"{s[x][k]['mean_cpu_seconds']:.0f}" for x in allx) + " |")
    L.append("")
    (OUT / "EXPLORATORY.md").write_text("\n".join(L))
    print("exploratory done", w1, w2)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("split", "validity", "headroom", "primary", "exploratory"))
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    {"split": cmd_split, "validity": cmd_validity, "headroom": cmd_headroom, "primary": cmd_primary,
     "exploratory": cmd_exploratory}[a.cmd](a)


if __name__ == "__main__":
    main()
