#!/usr/bin/env python3
"""IC046 study runner, following PREREG.md (frozen) sections 7-10 and 12.

Subcommands (run in this order):
  validity     section 8 checks
  headroom     section 7 headroom gate on the held-out matrix (before any arm comparison)
  primary      section 9 metric for B1, B2, B3, M on the capped-CPU-seconds grid and the
               section 10 decision at the primary budget (requires the headroom record)
  exploratory  section 12: C1, C2 on the CPU-seconds grid; equal-runs grid for all arms
  (replication: the SAT 2022 layout differs from 2023; see results/REPLICATION_SAT2022_LAYOUT.md)

The method code in ic046/ is used unchanged with its defaults (sample_tiebreak
"nmin", no epsilon_target). One pass per (arm, seed) to the largest budget with
checkpoint snapshots, as in tools/noise_pilot.py. Files under pilot/ are only read.
"""
from __future__ import annotations

import argparse
import hashlib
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
from ic046.utilities import default_family  # noqa: E402

RESULTS = REPO / "results"
SEEDS = list(range(100))
RULE_ARMS = ("B1", "B2", "B3", "M")
BASELINES = ("B1", "B2", "B3")
HEADROOM_NOISE = 0.0154          # [CLOSED-E]: h < 3 x 0.0051
GO_R, KILL_R = 0.30, 0.10
ZIP_SHA = "97083bfa320cb980d6943e6d1ae7ae4cd951ea8de5dc38b2598df84a4e3a2bb6"
PILOTS = {"index": REPO / "pilot" / "noise_pilot_b1b2b3.json", "nmin": REPO / "pilot" / "noise_pilot_b1b2b3_nmin.json"}


def git_head() -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.resolve().parent == (REPO / "pilot").resolve():
        raise SystemExit("refusing to write under pilot/")
    path.write_text(json.dumps(obj, indent=1))


# --------------------------------------------------------------------------- data
_MATS: dict = {}


def matrices(dataset: str):
    """(train, heldout) runtime matrices for 'sat2023' or a replication dataset."""
    if dataset not in _MATS:
        if dataset == "sat2023":
            tr, ho, _ = data.load_matrices()
        else:
            raise SystemExit(f"no loader for dataset {dataset!r} (see results/REPLICATION_SAT2022_LAYOUT.md)")
        _MATS[dataset] = (tr, ho)
    return _MATS[dataset]


# --------------------------------------------------------------------------- arms
def _one(args):
    """One pass of an arm for one seed; snapshots at every grid budget."""
    dataset, arm, seed, grid, unit = args
    train, held = matrices(dataset)
    mr = evaluate.max_regret(held)
    res = arms.ARMS[arm](train, seed, grid[-1], budget_unit=unit, checkpoints=grid[:-1])
    out = []
    for b in grid:
        choice, n_runs, cpu = res.snapshots[float(b)]
        out.append({"arm": arm, "seed": seed, "budget": float(b), "choice": int(choice), "n_runs": int(n_runs),
                    "cpu_seconds": float(cpu), "heldout_max_regret": float(mr[choice])})
    return out


def _check(args):
    dataset, arm, seed, b, grid, unit = args
    train, _ = matrices(dataset)
    one = arms.ARMS[arm](train, seed, grid[-1], budget_unit=unit, checkpoints=grid[:-1])
    ind = arms.ARMS[arm](train, seed, b, budget_unit=unit)
    return {"arm": arm, "seed": seed, "budget": float(b),
            "equal": one.snapshots[float(b)] == (ind.choice, ind.n_runs, ind.cpu_seconds)}


def run_arms(dataset, arm_list, grid, unit, workers):
    t0 = time.time()
    with ProcessPoolExecutor(workers) as ex:
        recs = [r for chunk in ex.map(_one, [(dataset, a, s, list(grid), unit) for a in arm_list for s in SEEDS])
                for r in chunk]
        checks = list(ex.map(_check, [(dataset, a, s, b, list(grid), unit) for a in arm_list for s in (0, 1)
                                      for b in grid[:3]]))
    return recs, checks, time.time() - t0


def table(recs, arm_list, grid):
    """Per arm, per budget: mean/SD/SE of held-out regret, mean runs, mean CPU-s; and a seed x budget array."""
    reg = {}
    summ = {}
    for a in arm_list:
        R = np.full((len(SEEDS), len(grid)), np.nan)
        N = np.zeros_like(R)
        C = np.zeros_like(R)
        for r in recs:
            if r["arm"] != a:
                continue
            j = [float(b) for b in grid].index(r["budget"])
            R[r["seed"], j], N[r["seed"], j], C[r["seed"], j] = r["heldout_max_regret"], r["n_runs"], r["cpu_seconds"]
        assert not np.isnan(R).any()
        reg[a] = R
        summ[a] = [{"budget": float(b), "mean": float(R[:, j].mean()), "sd": float(R[:, j].std(ddof=1)),
                    "se": float(R[:, j].std(ddof=1) / np.sqrt(len(SEEDS))), "mean_n_runs": float(N[:, j].mean()),
                    "mean_cpu_seconds": float(C[:, j].mean())} for j, b in enumerate(grid)]
    return summ, reg


# --------------------------------------------------------------------------- section 8
def cmd_validity(a):
    t0 = time.time()
    pt = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q"], cwd=REPO, capture_output=True, text=True)
    last = pt.stdout.strip().splitlines()[-1]
    zip_path = REPO / "data" / "sc2023-detailed-results.zip"
    zsha = sha256(zip_path)
    import pandas as pd
    df = pd.read_csv(data.DEFAULT_CSV)
    solvers = data.solver_names()
    M = df[solvers].to_numpy(float)
    tr, ho, _ = data.load_matrices()
    mu = budget.mean_capped_runtime(tr)
    grid = budget.cpu_grid(mu)
    B = budget.primary_cpu_budget(mu)
    checks = {
        "pytest": last, "pytest_returncode": pt.returncode,
        "zip_sha256": zsha, "zip_sha256_ok": zsha == ZIP_SHA,
        "rows": int(df.shape[0]), "solver_columns": len(solvers), "shape_ok": M.shape == (400, 42),
        "missing_cells": int(np.isnan(M).sum()),
        "n_stored_10000": int((M == 10000).sum()),
        "max_below_10000": float(M[M != 10000].max()),
        "no_value_in_[5000,10000)": bool(not ((M >= 5000) & (M != 10000)).any()),
        "stored_10000_censored_by_sampler": all(not __import__("ic046.sampler", fromlist=["x"]).capped_sample(10000.0, k)[1]
                                                for k in (100, 1000, 5000)),
        "stored_10000_utility_zero": bool(np.all(evaluate.expected_utilities(np.array([[10000.0]]))[0] == 0)),
        "train_heldout_shapes": [list(tr.shape), list(ho.shape)],
        "mu_s": mu, "primary_budget_s": B, "cpu_grid_s": list(grid),
        "mu_expected": 2617.4310278813095, "primary_expected": 8794568.2536812,
    }
    checks["mu_ok"] = mu == checks["mu_expected"]
    checks["primary_ok"] = B == checks["primary_expected"]
    checks["grid_rule_ok"] = list(grid) == [mu * 42 * r for r in (10, 20, 40, 80, 160, 320)] and grid[3] == B
    checks["section8_pass"] = bool(pt.returncode == 0 and checks["zip_sha256_ok"] and checks["shape_ok"]
                                   and checks["missing_cells"] == 0 and checks["no_value_in_[5000,10000)"]
                                   and checks["stored_10000_censored_by_sampler"] and checks["stored_10000_utility_zero"]
                                   and checks["mu_ok"] and checks["primary_ok"] and checks["grid_rule_ok"])
    checks["code_commit"] = git_head()
    checks["wall_seconds"] = time.time() - t0
    write_json(RESULTS / "validity_sat2023.json", checks)
    md = ["# Section 8 validity checks, SAT Competition 2023 main track", "",
          f"Outcome: **{'PASS' if checks['section8_pass'] else 'FAIL (INVALID)'}**. Code commit `{checks['code_commit'][:7]}`.", "",
          f"- Unit tests: `{last}`.",
          f"- Zip SHA-256 `{zsha}` ({'matches' if checks['zip_sha256_ok'] else 'does NOT match'} the recorded value).",
          f"- Matrix: {checks['rows']} instances x {checks['solver_columns']} solvers; missing cells: {checks['missing_cells']}; stored 10000: {checks['n_stored_10000']}; largest value below 10000: {checks['max_below_10000']} s; no value in [5000, 10000): {checks['no_value_in_[5000,10000)']}.",
          f"- Stored 10000 is censored by the sampler at every captime and has utility 0 under every u in U: {checks['stored_10000_censored_by_sampler'] and checks['stored_10000_utility_zero']}.",
          f"- [CLOSED-F]: mu = {mu!r} s; primary B = {B!r} s; CPU-seconds grid = {', '.join(repr(g) for g in grid)} s.", ""]
    (RESULTS / "VALIDITY_SAT2023.md").write_text("\n".join(md))
    print(json.dumps({k: checks[k] for k in ("pytest", "zip_sha256_ok", "shape_ok", "missing_cells", "mu_s", "primary_budget_s", "section8_pass")}))


# --------------------------------------------------------------------------- section 7
def headroom(dataset):
    _, held = matrices(dataset)
    fam = default_family()
    mr = evaluate.max_regret(held, fam)
    per_u = []
    for u in fam:
        i = evaluate.single_utility_best(held, u)
        per_u.append({"utility": u.name, "best_solver_index": i, "max_over_U_regret": float(mr[i])})
    lowest = min(p["max_over_U_regret"] for p in per_u)
    i_mm = evaluate.full_data_minimax_solver(held, fam)
    h = lowest - float(mr[i_mm])
    within = h < HEADROOM_NOISE
    return {"dataset": dataset, "per_u_best_fixed_solver": per_u,
            "lowest_max_over_U_regret_among_per_u_best": lowest,
            "full_data_minimax_solver_index": i_mm, "full_data_minimax_max_over_U_regret": float(mr[i_mm]),
            "h": h, "noise_threshold": HEADROOM_NOISE, "h_within_noise": bool(within),
            "headroom_gate": "low headroom (INCONCLUSIVE; arm comparison exploratory)" if within else "passed",
            "rule": "h = (lowest max-over-U regret among the per-u best fixed single-utility solvers) - (max-over-U regret of the full-data minimax-regret solver), all on the held-out matrix; within noise iff h < 0.0154 ([CLOSED-E])",
            "code_commit": git_head()}


def cmd_headroom(a):
    out = headroom(a.dataset)
    tag = "" if a.dataset == "sat2023" else f"_{a.dataset}"
    write_json(RESULTS / f"headroom{tag}.json", out)
    md = [f"# Section 7 headroom gate ({a.dataset}{', replication' if tag else ''})", "",
          "Computed on the held-out matrix before any arm comparison" + (" for this dataset." if tag else "."), "",
          "| Utility | Best fixed solver (index) | Its max-over-U regret |", "|---|---|---|"]
    md += [f"| {p['utility']} | {p['best_solver_index']} | {p['max_over_U_regret']:.6f} |" for p in out["per_u_best_fixed_solver"]]
    md += ["", f"- Lowest max-over-U regret among the per-u best fixed solvers: {out['lowest_max_over_U_regret_among_per_u_best']:.6f}",
           f"- Full-data minimax-regret solver (index {out['full_data_minimax_solver_index']}): max-over-U regret {out['full_data_minimax_max_over_U_regret']:.6f}",
           f"- h = {out['h']:.6f}; noise threshold 0.0154; within noise: {out['h_within_noise']}",
           f"- Headroom gate: **{out['headroom_gate']}**", ""]
    (RESULTS / f"HEADROOM{tag.upper()}.md").write_text("\n".join(md))
    print(json.dumps({k: out[k] for k in ("lowest_max_over_U_regret_among_per_u_best", "full_data_minimax_max_over_U_regret", "h", "headroom_gate")}))


# --------------------------------------------------------------------------- sections 9-10
def decide(summ, reg, grid, B, headroom_passed):
    j = [float(b) for b in grid].index(float(B))
    means = {a: summ[a][j]["mean"] for a in BASELINES}
    best_mean = min(means.values())
    tied = [a for a in BASELINES if means[a] == best_mean]
    best = tied[0]
    D_s = reg[best][:, j] - reg["M"][:, j]
    D = float(D_s.mean())
    se = float(D_s.std(ddof=1) / np.sqrt(len(SEEDS)))
    r = D / best_mean if best_mean > 0 else float("nan")
    inside = D < 3 * se
    if not headroom_passed:
        word, why = "INCONCLUSIVE", "low headroom"
    elif r >= GO_R and not inside:
        word, why = "GO", "r >= 0.30 and D >= 3 x SE_D"
    elif r < KILL_R or inside:
        word, why = "KILL", ("r < 0.10" if r < KILL_R else "") + (" and " if (r < KILL_R and inside) else "") + ("D < 3 x SE_D (inside noise)" if inside else "")
    else:
        word, why = "INCONCLUSIVE", "0.10 <= r < 0.30 with D >= 3 x SE_D"
    band = "r >= 0.30" if r >= GO_R else ("r < 0.10" if r < KILL_R else "0.10 <= r < 0.30")
    return {"primary_budget_s": float(B), "baseline_means_at_B": means,
            "best_baseline_rule": "the arm among B1, B2, B3 with the lowest mean held-out max-over-U regret at B; exact ties: all tied arms named, their common mean used (per-seed values of the lowest-index tied arm; tied arms with identical per-seed values give the same D_s)",
            "best_baseline_arms": tied, "best_baseline_mean": best_mean,
            "tied_arms_identical_per_seed": bool(all(np.array_equal(reg[t][:, j], reg[best][:, j]) for t in tied)),
            "M_mean": summ["M"][j]["mean"], "D": D, "SE_D": se, "three_SE_D": 3 * se, "r": r,
            "D_inside_noise": bool(inside), "r_band": band, "headroom_gate_passed": bool(headroom_passed),
            "decision": word, "decision_reason": why.strip()}


def cmd_primary(a):
    ds = a.dataset
    tag = "" if ds == "sat2023" else f"_{ds}"
    hpath = RESULTS / f"headroom{tag}.json"
    if not hpath.exists():
        raise SystemExit("headroom record missing: run the headroom gate first")
    hr = json.loads(hpath.read_text())
    train, _ = matrices(ds)
    mu = budget.mean_capped_runtime(train)
    grid = list(budget.cpu_grid(mu))
    B = budget.primary_cpu_budget(mu)
    recs, checks, wall = run_arms(ds, RULE_ARMS, grid, "cpu_seconds", a.workers)
    summ, reg = table(recs, RULE_ARMS, grid)
    pilot_match = None
    if ds == "sat2023":
        pilot_match = {}
        key = lambda r: (r["arm"], r["seed"], r["budget"])
        mine = {key(r): r for r in recs}
        for name, path in PILOTS.items():
            prec = json.loads(path.read_text())["records"]
            for arm in BASELINES:
                if name == "index" and arm == "B3":
                    continue
                sub = [r for r in prec if r["arm"] == arm]
                bad = [key(r) for r in sub if mine.get(key(r)) != r]
                pilot_match[f"{arm}_vs_{name}_pilot"] = {"records": len(sub), "mismatches": len(bad), "first": bad[:3]}
        if any(v["mismatches"] for v in pilot_match.values()):
            write_json(RESULTS / "primary_sat2023_PILOT_MISMATCH.json", {"pilot_match": pilot_match})
            raise SystemExit(f"pilot mismatch: {pilot_match}")
    dec = decide(summ, reg, grid, B, hr["headroom_gate"] == "passed")
    out = {"dataset": ds, "label": "primary (section 9-10)" if ds == "sat2023" else "replication ([CLOSED-D]); does not change the SAT 2023 decision",
           "code_commit": git_head(), "seeds": SEEDS, "mu_s": mu, "cpu_grid_s": grid, "primary_budget_s": B,
           "headroom": {k: hr[k] for k in ("h", "h_within_noise", "headroom_gate")},
           "decision_at_B": dec, "arm_comparison_status": "rule" if hr["headroom_gate"] == "passed" else "exploratory (low headroom)",
           "summary_per_arm_grid": summ, "pilot_match": pilot_match,
           "snapshot_checks_vs_independent_runs": checks, "wall_seconds": wall, "records": recs}
    stem = "primary_sat2023" if ds == "sat2023" else f"replication_{ds}"
    write_json(RESULTS / f"{stem}.json", out)
    write_primary_md(out, RESULTS / f"{stem.upper()}.md")
    if dec["decision"] == "KILL" and ds == "sat2023":
        write_failure_report(out)
    print(json.dumps({"decision": dec, "wall": wall}, default=str))


def write_primary_md(out, path):
    dec = out["decision_at_B"]
    B = out["primary_budget_s"]
    j = [round(x["budget"], 6) for x in out["summary_per_arm_grid"]["B1"]].index(round(B, 6))
    L = [f"# {'Primary comparison' if out['dataset'] == 'sat2023' else 'Replication'}: {out['dataset']}", "",
         f"Label: {out['label']}. Code commit `{out['code_commit'][:7]}`. Seeds 0..99. Arms B1, B2, B3, M with default settings (sampling tie-break nmin, no epsilon target). Metric: held-out max-over-U regret of the returned candidate. Budget unit: capped CPU-seconds; mu = {out['mu_s']!r} s; primary B = {B!r} s.", "",
         f"Headroom gate: h = {out['headroom']['h']:.6f} ({out['headroom']['headroom_gate']}). Arm comparison status: {out['arm_comparison_status']}.", "",
         "## Decision at the primary budget B (section 10)", "",
         "| Arm | Mean | SD | SE | Mean runs | Mean CPU-s |", "|---|---|---|---|---|---|"]
    for a in RULE_ARMS:
        r = out["summary_per_arm_grid"][a][j]
        L.append(f"| {a} | {r['mean']:.6f} | {r['sd']:.6f} | {r['se']:.6f} | {r['mean_n_runs']:.1f} | {r['mean_cpu_seconds']:.1f} |")
    L += ["", f"- Best same-objective baseline: {', '.join(dec['best_baseline_arms'])} (mean {dec['best_baseline_mean']:.6f}). Rule: {dec['best_baseline_rule']}.",
          f"- D = mean_s (R_best(s) - R_M(s)) = {dec['D']:.6f}; SE_D = {dec['SE_D']:.6f}; 3 x SE_D = {dec['three_SE_D']:.6f}; D inside noise: {dec['D_inside_noise']}.",
          f"- r = D / best-baseline mean = {dec['r']:.6f} ({dec['r_band']}).",
          f"- **Decision: {dec['decision']}** ({dec['decision_reason']}).", "",
          "## Section 9 metric over the grid (the decision uses only the primary budget)", "",
          "| Budget (CPU-s) | " + " | ".join(f"{a} mean (SE)" for a in RULE_ARMS) + " | " + " | ".join(f"{a} runs" for a in RULE_ARMS) + " |",
          "|---|" + "---|" * (2 * len(RULE_ARMS))]
    for k, b in enumerate(out["cpu_grid_s"]):
        row = [f"{b:.1f}" + (" (B)" if k == j else "")]
        row += [f"{out['summary_per_arm_grid'][a][k]['mean']:.4f} ({out['summary_per_arm_grid'][a][k]['se']:.4f})" for a in RULE_ARMS]
        row += [f"{out['summary_per_arm_grid'][a][k]['mean_n_runs']:.0f}" for a in RULE_ARMS]
        L.append("| " + " | ".join(row) + " |")
    if out.get("pilot_match"):
        L += ["", "Consistency with the recorded baselines-only pilots (records equal for every seed and budget): " +
              "; ".join(f"{k}: {v['records'] - v['mismatches']}/{v['records']}" for k, v in out["pilot_match"].items()) + "."]
    L += [f"Checkpoint snapshots equal independent runs on the re-checked subset: {all(c['equal'] for c in out['snapshot_checks_vs_independent_runs'])}.", ""]
    path.write_text("\n".join(L))


def write_failure_report(out):
    dec = out["decision_at_B"]
    txt = f"""# IC046 failure report (SAT Competition 2023, primary decision)

The pre-registered decision rule (PREREG.md, section 10) gives **KILL** at the primary budget B = {out['primary_budget_s']!r} capped CPU-seconds.

- Headroom gate (section 7): h = {out['headroom']['h']:.6f}, threshold 0.0154: {out['headroom']['headroom_gate']}.
- Best same-objective baseline: {', '.join(dec['best_baseline_arms'])}, mean held-out max-over-U regret {dec['best_baseline_mean']:.6f}.
- Method M: mean held-out max-over-U regret {dec['M_mean']:.6f}.
- D = {dec['D']:.6f}, SE_D = {dec['SE_D']:.6f}, 3 x SE_D = {dec['three_SE_D']:.6f}; r = {dec['r']:.6f}.
- Reason: {dec['decision_reason']}.

In plain words: at equal capped CPU-seconds, the method did not reduce worst-case regret over the utility family by the pre-registered margin relative to the best simple procedure targeting the same objective. The claim under test is not supported on this dataset. Details: `results/PRIMARY_SAT2023.md`, `results/primary_sat2023.json`.
"""
    (REPO / "FAILURE_REPORT.md").write_text(txt)


# --------------------------------------------------------------------------- section 12
def cmd_exploratory(a):
    ds = a.dataset
    train, _ = matrices(ds)
    mu = budget.mean_capped_runtime(train)
    grid = list(budget.cpu_grid(mu))
    out = {"label": "EXPLORATORY (section 12); not part of the decision rule", "dataset": ds, "code_commit": git_head()}
    recs_c, chk_c, w1 = run_arms(ds, ("C1", "C2"), grid, "cpu_seconds", a.workers)
    out["context_arms_cpu_grid"] = {"grid_s": grid, "summary": table(recs_c, ("C1", "C2"), grid)[0], "checks": chk_c, "wall_seconds": w1}
    rgrid = [float(x) for x in budget.RUN_GRID]
    all_arms = ("B1", "B2", "B3", "M", "C1", "C2")
    recs_r, chk_r, w2 = run_arms(ds, all_arms, rgrid, "runs", a.workers)
    out["equal_runs_grid"] = {"grid_runs": rgrid, "summary": table(recs_r, all_arms, rgrid)[0], "checks": chk_r, "wall_seconds": w2}
    out["records_context_cpu"] = recs_c
    out["records_equal_runs"] = recs_r
    stem = "exploratory_sat2023" if ds == "sat2023" else f"exploratory_{ds}"
    write_json(RESULTS / f"{stem}.json", out)
    L = [f"# EXPLORATORY results ({ds}), section 12: not part of the decision rule", "",
         f"Every number here is exploratory and does not change the primary decision. Code commit `{out['code_commit'][:7]}`; seeds 0..99; metric: held-out max-over-U regret.", "",
         "## Context arms C1, C2 on the capped-CPU-seconds grid (EXPLORATORY)", "",
         "| Budget (CPU-s) | C1 mean (SE) | C2 mean (SE) | C1 runs | C2 runs |", "|---|---|---|---|---|"]
    s = out["context_arms_cpu_grid"]["summary"]
    for k, b in enumerate(grid):
        L.append(f"| {b:.1f} | {s['C1'][k]['mean']:.4f} ({s['C1'][k]['se']:.4f}) | {s['C2'][k]['mean']:.4f} ({s['C2'][k]['se']:.4f}) | {s['C1'][k]['mean_n_runs']:.0f} | {s['C2'][k]['mean_n_runs']:.0f} |")
    L += ["", "## Equal-runs grid, all arms (EXPLORATORY)", "",
          "| Runs | " + " | ".join(f"{x} mean (SE)" for x in all_arms) + " | " + " | ".join(f"{x} CPU-s" for x in all_arms) + " |",
          "|---|" + "---|" * (2 * len(all_arms))]
    s = out["equal_runs_grid"]["summary"]
    for k, b in enumerate(rgrid):
        L.append(f"| {int(b)} | " + " | ".join(f"{s[x][k]['mean']:.4f} ({s[x][k]['se']:.4f})" for x in all_arms) + " | "
                 + " | ".join(f"{s[x][k]['mean_cpu_seconds']:.0f}" for x in all_arms) + " |")
    L.append("")
    (RESULTS / f"{stem.upper()}.md").write_text("\n".join(L))
    print("exploratory done", w1, w2)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("validity", "headroom", "primary", "exploratory"))
    p.add_argument("--dataset", default="sat2023")
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    {"validity": cmd_validity, "headroom": cmd_headroom, "primary": cmd_primary, "exploratory": cmd_exploratory}[a.cmd](a)


if __name__ == "__main__":
    main()
