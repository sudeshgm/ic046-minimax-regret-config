#!/usr/bin/env python3
"""IC046 Protocol 3 (PROTOCOL3_PREREG.md): ASlib SAT11-HAND (coseal/aslib_data @ 551b22b).

Subcommands, in order:
  split        write split/protocol3_sat11hand_split.json from the section 3 rule
  validity     section 6 checks; records mu, grid and B (data descriptions)
  headroom     section 7 headroom gate on the held-out matrix (requires the frozen prereg)
  primary      section 8 metric for B1, B2, B3, M and the section 9 decision at B (requires the frozen prereg)
  exploratory  section 10: C1, C2 on the CPU-seconds grid; equal-runs grid (EXPLORATORY; requires the frozen prereg)

ic046/ is used unchanged. The section 9 decision uses tools/run_study.py `table` and `decide`
unchanged. Grid: mu x 15 x {10, ..., 320} (ic046.budget.cpu_grid is not used; it is written for
N = 42). Raw files are fetched by URL at the pinned commit into the gitignored data/ and never
committed. Any runstatus other than "ok" is stored as 10000 (the ic046 code for "not solved within
5000 s"), i.e. right-censored at 5000 s.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from ic046 import arms, budget, evaluate  # noqa: E402
from ic046.sampler import capped_sample  # noqa: E402
from ic046.utilities import default_family  # noqa: E402
import run_study  # noqa: E402  (decision rule and table helpers, used unchanged)

COMMIT = "551b22beef8df17de59286b4822ef720e0aa4d6f"
BASE_URL = f"https://raw.githubusercontent.com/coseal/aslib_data/{COMMIT}"
DATA_DIR = REPO / "data" / "aslib_sat11hand"
# file name -> (path in the repository at COMMIT, SHA-256, bytes)
FILES = {
    "algorithm_runs.arff": ("SAT11-HAND/algorithm_runs.arff", "8bdbd305e8f7c6bb337c546cff67a99a0dcbcae7ed95b2247808e375af1a7f8c", 471208),
    "description.txt": ("SAT11-HAND/description.txt", "0e23dc6b70a69caac52b4bd1ff4746ea0dae2e9e52068cce70ff79029641a2f1", 7208),
    "readme.txt": ("SAT11-HAND/readme.txt", "182e2874eac98ff344532306fb5794f96cbfd4a153c1a88127144f9f83bc1b1c", 580),
    "README.md": ("README.md", "03f1915ebf625383565577a439af6b1f6fe8cd44232bb2deeef669ab063206bf", 3035),
}
# candidate index = order of metainfo_algorithms in description.txt (ASCII order), 0..14
SOLVERS = ["CryptoMiniSat_Strange-Night2-st_fixed_", "MPhaseSAT_2011-02-15", "PicoSAT_941", "QuteRSat_2011-05-12_fixed_",
           "RestartSAT_B95", "SAT07referencesolverminisat_SAT2007", "SAT09referencesolverclasp_1.2.0-SAT09-32",
           "SApperloT2010_2011-05-15_fixed_", "Sol_2011-04-04", "clasp_2.0-R4092-crafted", "glucose_2", "jMiniSat_2011",
           "sathys_2011-04-01", "sattime+_2011-03-02", "sattime_2011-03-02"]
N = 15
N_INSTANCES = 296
N_TRAIN = 148
CUTOFF = 5000.0
SALT = "ic046-p3"
STORED_UNSOLVED = 10000.0
RUNS_PER_CANDIDATE = (10, 20, 40, 80, 160, 320)
PRIMARY_INDEX = 3
SPLIT_PATH = REPO / "split" / "protocol3_sat11hand_split.json"
OUT = REPO / "results" / "protocol3"
PREREG = REPO / "PROTOCOL3_PREREG.md"
PREREG_HASH = REPO / "PROTOCOL3_PREREG.githash"
IC046_PIN = "b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4"
SEEDS = list(range(100))
RULE_ARMS = ("B1", "B2", "B3", "M")
# files that Protocol 3 must leave byte-identical to the commit it started from
PROTECTED = ["PREREG.md", "PROTOCOL2_PREREG.md", "PREREG.githash", "PROTOCOL2_PREREG.githash", "ic046",
             "results/PRIMARY_SAT2023.md", "results/primary_sat2023.json", "results/HEADROOM.md", "results/headroom.json",
             "results/VALIDITY_SAT2023.md", "results/validity_sat2023.json", "results/EXPLORATORY_SAT2023.md",
             "results/exploratory_sat2023.json", "results/protocol2", "split/instance_split.json",
             "split/protocol2_sat2024_split.json"]
PROTECTED_BASE = "ac0834368d594618d74b3c156500b0cd07f6e8d8"  # cpu-agent HEAD when Protocol 3 was started


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_head() -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1))


# --------------------------------------------------------------------------- data
def fetch(name: str) -> Path:
    """Download one file at the pinned commit unless a copy with the recorded SHA-256 is present;
    refuse a mismatching download."""
    rel, sha, _ = FILES[name]
    path = DATA_DIR / name
    if path.exists() and sha256_bytes(path.read_bytes()) == sha:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(name + ".partial")
    urllib.request.urlretrieve(f"{BASE_URL}/{rel}", tmp)
    digest = sha256_bytes(tmp.read_bytes())
    if digest != sha:
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"SHA-256 mismatch for {name}: {digest} != {sha}")
    tmp.replace(path)
    return path


def parse_arff(text: str) -> tuple[list[str], list[list[str]]]:
    """Minimal ARFF reader for ASlib algorithm_runs.arff: attribute names and data rows (strings).
    Rejects quoted values and rows with the wrong field count rather than guessing."""
    attrs, rows, in_data = [], [], False
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("%"):
            continue
        if not in_data:
            u = s.upper()
            if u.startswith("@ATTRIBUTE"):
                attrs.append(s.split()[1])
            elif u == "@DATA":
                in_data = True
            continue
        if "'" in s or '"' in s:
            raise ValueError(f"quoted ARFF value not supported: {s[:80]}")
        f = [x.strip() for x in s.split(",")]
        if len(f) != len(attrs):
            raise ValueError(f"ARFF row has {len(f)} fields, expected {len(attrs)}: {s[:80]}")
        rows.append(f)
    return attrs, rows


def runs_table() -> list[dict]:
    attrs, rows = parse_arff(fetch("algorithm_runs.arff").read_text(encoding="utf-8"))
    if attrs != ["instance_id", "repetition", "algorithm", "runtime", "runstatus"]:
        raise SystemExit(f"unexpected ARFF attributes {attrs}")
    return [dict(zip(attrs, r)) for r in rows]


def to_matrix(runs: list[dict], instances: list[str]) -> np.ndarray:
    """(len(instances), N) matrix, columns = SOLVERS. runstatus ok -> stored runtime;
    any other runstatus -> 10000 (not solved within 5000 s; right-censored at 5000)."""
    row = {x: k for k, x in enumerate(instances)}
    col = {a: k for k, a in enumerate(SOLVERS)}
    M = np.full((len(instances), N), np.nan)
    for r in runs:
        if r["instance_id"] in row:
            M[row[r["instance_id"]], col[r["algorithm"]]] = float(r["runtime"]) if r["runstatus"] == "ok" else STORED_UNSOLVED
    return M


def instance_ids(runs: list[dict]) -> list[str]:
    seen, out = set(), []
    for r in runs:
        if r["instance_id"] not in seen:
            seen.add(r["instance_id"]); out.append(r["instance_id"])
    return out


def split_rule(names) -> tuple[list[str], list[str]]:
    order = sorted(names, key=lambda h: hashlib.sha256((h + SALT).encode("utf-8")).hexdigest())
    return order[:N_TRAIN], order[N_TRAIN:]


def load_split() -> tuple[list[str], list[str]]:
    d = json.loads(SPLIT_PATH.read_text())
    return d["train_instances"], d["heldout_instances"]


_MATS: dict = {}


def matrices() -> tuple[np.ndarray, np.ndarray]:
    """(train, heldout) matrices, rows in split-file order, columns = SOLVERS."""
    if "m" not in _MATS:
        runs = runs_table()
        tr, ho = load_split()
        _MATS["m"] = (to_matrix(runs, tr), to_matrix(runs, ho))
    return _MATS["m"]


def cpu_grid(mu: float) -> list[float]:
    """mu x 15 x {10, ..., 320} = mu x {150, 300, 600, 1200, 2400, 4800} (integer run counts
    first, so grid[3] is exactly mu x 1200)."""
    return [mu * (N * r) for r in RUNS_PER_CANDIDATE]


def require_frozen():
    if not PREREG_HASH.exists():
        raise SystemExit("PROTOCOL3_PREREG.md is not frozen (no PROTOCOL3_PREREG.githash): refusing to compute headroom or arms")
    h = PREREG_HASH.read_text().strip()
    r = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", h, "--", "PROTOCOL3_PREREG.md"])
    if r.returncode != 0:
        raise SystemExit("PROTOCOL3_PREREG.md differs from its freeze commit: refusing")
    v = json.loads((OUT / "validity.json").read_text())
    if not v["section6_pass"]:
        raise SystemExit("section 6 validity failed: INVALID")


# --------------------------------------------------------------------------- split
def cmd_split(a):
    tr, ho = split_rule(instance_ids(runs_table()))
    write_json(SPLIT_PATH, {"rule": f"sort instance_id strings by SHA-256(instance_id + '{SALT}') hex digest (UTF-8, ascending); first {N_TRAIN} train, last {N_INSTANCES - N_TRAIN} held-out (PROTOCOL3_PREREG.md section 3)",
                            "dataset": f"ASlib SAT11-HAND, coseal/aslib_data @ {COMMIT}, algorithm_runs.arff",
                            "salt": SALT, "train_instances": tr, "heldout_instances": ho})
    print("split written", len(tr), len(ho))


# --------------------------------------------------------------------------- section 6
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


def protocol2_reproduction() -> dict:
    """Protocol 2 headroom values reproduce results/protocol2/headroom.json exactly (code_commit excluded)."""
    import protocol2
    rec = json.loads((REPO / "results" / "protocol2" / "headroom.json").read_text())
    now = json.loads(json.dumps(protocol2.headroom()))
    keys = [k for k in rec if k != "code_commit"]
    eq = {k: rec[k] == now.get(k) for k in keys}
    return {"headroom_fields_equal": eq, "key_sets_equal": set(keys) == set(now), "all_equal": bool(all(eq.values()) and set(keys) == set(now))}


def describe(runs: list[dict]) -> dict:
    c = {}
    c["n_rows"] = len(runs)
    c["repetitions"] = sorted({r["repetition"] for r in runs})
    c["runstatus_counts"] = {s: sum(r["runstatus"] == s for r in runs) for s in sorted({r["runstatus"] for r in runs})}
    names = instance_ids(runs)
    c["n_instances"] = len(names); c["unique_instance_names"] = len(set(names)) == len(names)
    c["algorithms"] = sorted({r["algorithm"] for r in runs}); c["algorithms_ok"] = set(c["algorithms"]) == set(SOLVERS)
    pairs = [(r["instance_id"], r["algorithm"]) for r in runs]
    c["duplicate_instance_algorithm_pairs"] = len(pairs) - len(set(pairs))
    M = to_matrix(runs, names)
    c["shape"] = list(M.shape); c["shape_ok"] = M.shape == (N_INSTANCES, N)
    c["missing_cells"] = int(np.isnan(M).sum())
    ok = np.array([float(r["runtime"]) for r in runs if r["runstatus"] == "ok"])
    non = np.array([float(r["runtime"]) for r in runs if r["runstatus"] != "ok"])
    c["n_censored_cells"] = int((M == STORED_UNSOLVED).sum())
    c["censored_fraction"] = c["n_censored_cells"] / M.size
    c["max_uncensored_runtime_s"] = float(ok.max()); c["min_uncensored_runtime_s"] = float(ok.min())
    c["max_uncensored_below_cutoff"] = bool(ok.max() < CUTOFF)
    c["non_ok_stored_runtime_values"] = sorted(set(float(x) for x in non))
    c["negative_runtimes"] = int((np.concatenate([ok, non]) < 0).sum())
    c["instances_unsolved_by_all"] = int((M == STORED_UNSOLVED).all(axis=1).sum())
    return c


def cmd_validity(a):
    t0 = time.time()
    c = {"dataset": f"ASlib SAT11-HAND, coseal/aslib_data @ {COMMIT}"}
    files = {}
    for name, (rel, sha, nbytes) in FILES.items():
        b = fetch(name).read_bytes()
        files[name] = {"url": f"{BASE_URL}/{rel}", "sha256": sha256_bytes(b), "bytes": len(b),
                       "ok": sha256_bytes(b) == sha and len(b) == nbytes}
    c["files"] = files; c["files_ok"] = all(f["ok"] for f in files.values())
    desc = (DATA_DIR / "description.txt").read_text()
    c["description_cutoff_5000"] = "algorithm_cutoff_time: 5000" in desc
    c["description_solver_order_ok"] = [l.strip()[:-1] for l in desc.split("metainfo_algorithms:")[1].split("number_of_feature_steps")[0].splitlines()
                                        if l.startswith("  ") and not l.startswith("    ")] == SOLVERS
    c["licence_text_in_README"] = "GPLv3" in (DATA_DIR / "README.md").read_text()
    runs = runs_table()
    c.update(describe(runs))
    c["stored_10000_censored_all_captimes"] = all(not capped_sample(STORED_UNSOLVED, k)[1] for k in arms.CAPTIME_SCHEDULE)
    c["stored_10000_utility_zero"] = bool(np.all(evaluate.expected_utilities(np.array([[STORED_UNSOLVED]]))[0] == 0))
    tr_h, ho_h = load_split()
    rtr, rho = split_rule(instance_ids(runs))
    c["split_reproduces"] = (tr_h == rtr and ho_h == rho)
    c["split_sizes"] = [len(tr_h), len(ho_h)]
    c["split_disjoint"] = not (set(tr_h) & set(ho_h)) and len(set(tr_h) | set(ho_h)) == N_INSTANCES
    c["ic046_identical_to_pin"] = ic046_identical()
    c["protected_files_unchanged"] = protected_unchanged()
    pt = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q"], cwd=REPO, capture_output=True, text=True)
    c["pytest"] = pt.stdout.strip().splitlines()[-1]; c["pytest_ok"] = pt.returncode == 0
    import protocol2
    rep23 = protocol2.sat2023_reproduction()
    c["sat2023_reproduction_all_equal"] = rep23["all_equal"]
    rep24 = protocol2_reproduction()
    c["protocol2_headroom_reproduction_all_equal"] = rep24["all_equal"]
    tr, ho = matrices()
    c["train_heldout_shapes"] = [list(tr.shape), list(ho.shape)]
    c["train_censored_cells"] = int((tr == STORED_UNSOLVED).sum())
    mu = budget.mean_capped_runtime(tr)
    grid = cpu_grid(mu)
    B = mu * 1200
    c["mu_s"] = mu; c["cpu_grid_s"] = grid; c["primary_budget_s"] = grid[PRIMARY_INDEX]
    c["equal_runs_grid"] = [N * r for r in RUNS_PER_CANDIDATE]
    c["grid_ok"] = grid == [mu * (15 * r) for r in (10, 20, 40, 80, 160, 320)] and grid[PRIMARY_INDEX] == B
    c["note"] = "mu, grid and B are data descriptions of the train matrix, not results of the claim. No headroom value, regret, per-utility winner, solver ranking or arm result was computed."
    c["section6_pass"] = bool(c["files_ok"] and c["description_cutoff_5000"] and c["description_solver_order_ok"]
                              and c["shape_ok"] and c["algorithms_ok"] and c["unique_instance_names"]
                              and c["repetitions"] == ["1"] and c["duplicate_instance_algorithm_pairs"] == 0
                              and c["missing_cells"] == 0 and c["max_uncensored_below_cutoff"] and c["negative_runtimes"] == 0
                              and set(c["runstatus_counts"]) <= {"ok", "timeout"}
                              and c["stored_10000_censored_all_captimes"] and c["stored_10000_utility_zero"]
                              and c["split_reproduces"] and c["split_sizes"] == [N_TRAIN, N_INSTANCES - N_TRAIN] and c["split_disjoint"]
                              and c["ic046_identical_to_pin"] and all(c["protected_files_unchanged"].values())
                              and c["pytest_ok"] and rep23["all_equal"] and rep24["all_equal"] and c["grid_ok"]
                              and tr.shape == (N_TRAIN, N) and ho.shape == (N_INSTANCES - N_TRAIN, N))
    c["code_commit"] = git_head(); c["wall_seconds"] = time.time() - t0
    c["code_files_sha256"] = {f: sha256_bytes((REPO / f).read_bytes()) for f in ("tools/protocol3.py", "tests/test_protocol3.py", "tools/run_study.py", "tools/protocol2.py")}
    c["code_tree_dirty"] = bool(subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "tools", "tests"], capture_output=True, text=True).stdout.strip())
    write_json(OUT / "validity.json", c)
    fl = "; ".join(f"`{k}` SHA-256 `{v['sha256']}` ({v['bytes']} B)" for k, v in files.items())
    md = ["# Protocol 3 section 6 validity checks (ASlib SAT11-HAND)", "",
          f"Outcome: **{'PASS' if c['section6_pass'] else 'FAIL (INVALID)'}**. Base commit `{c['code_commit']}`; tools/tests modified relative to it: {c['code_tree_dirty']}. Code file SHA-256: " + "; ".join(f"`{k}` `{v}`" for k, v in c["code_files_sha256"].items()) + ".", "",
          "These are data descriptions only. No headroom value, regret, per-utility winner, solver ranking or arm result was computed.", "",
          f"1. Files at coseal/aslib_data `{COMMIT}`: {fl}. All equal the recorded values: {c['files_ok']}. description.txt states cutoff 5000 s: {c['description_cutoff_5000']}; solver order equals the section 2 list: {c['description_solver_order_ok']}; README states GPLv3: {c['licence_text_in_README']}.",
          f"2. ARFF rows {c['n_rows']}; repetitions {c['repetitions']}; runstatus counts {c['runstatus_counts']}; duplicate (instance, solver) pairs {c['duplicate_instance_algorithm_pairs']}. Matrix {c['shape'][0]} x {c['shape'][1]}; unique instance names: {c['unique_instance_names']}; solvers equal the section 2 list: {c['algorithms_ok']}; missing cells {c['missing_cells']}.",
          f"3. Censoring: {c['n_censored_cells']} of {N_INSTANCES * N} cells non-ok (stored as 10000 = right-censored at 5000 s; {c['censored_fraction']:.4f}); stored runtime of every non-ok row: {c['non_ok_stored_runtime_values']}; largest uncensored runtime {c['max_uncensored_runtime_s']} s (< 5000: {c['max_uncensored_below_cutoff']}); smallest {c['min_uncensored_runtime_s']} s; negative runtimes {c['negative_runtimes']}; instances unsolved by all 15 solvers {c['instances_unsolved_by_all']}. Stored 10000 censored at every captime and utility 0 under every u: {c['stored_10000_censored_all_captimes'] and c['stored_10000_utility_zero']}.",
          f"4. Split `split/protocol3_sat11hand_split.json` reproduces from the section 3 rule (salt `{SALT}`): {c['split_reproduces']}; sizes {c['split_sizes']}; disjoint and covering: {c['split_disjoint']}. Train / held-out shapes {c['train_heldout_shapes']}; train censored cells {c['train_censored_cells']}.",
          f"5. `ic046/` identical to `{IC046_PIN}`: {c['ic046_identical_to_pin']}; PREREG.md, PROTOCOL2_PREREG.md, SAT 2023 and Protocol 2 results and splits unchanged: {all(c['protected_files_unchanged'].values())}; test suite: `{c['pytest']}`.",
          f"6. SAT 2023 validity and headroom values reproduced exactly: {rep23['all_equal']}; Protocol 2 headroom values reproduced exactly: {rep24['all_equal']}.",
          f"7. mu = {mu!r} s (data description); grid = mu x 15 x {{10, 20, 40, 80, 160, 320}} = {', '.join(repr(g) for g in grid)} s; primary B = grid[3] = mu x 1200 = {grid[PRIMARY_INDEX]!r} s: {c['grid_ok']}. Equal-runs grid (exploratory): {c['equal_runs_grid']} runs.", ""]
    (OUT / "VALIDITY.md").write_text("\n".join(md))
    print(json.dumps({"section6_pass": c["section6_pass"], "mu": mu, "B": grid[PRIMARY_INDEX], "pytest": c["pytest"]}))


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
    return {"dataset": "aslib-sat11-hand", "per_u_best_fixed_solver": per_u,
            "lowest_max_over_U_regret_among_per_u_best": lowest,
            "full_data_minimax_solver_index": i_mm, "full_data_minimax_max_over_U_regret": float(mr[i_mm]),
            "max_over_U_regret_all_candidates": [float(x) for x in mr],
            "h": h, "noise_threshold": run_study.HEADROOM_NOISE, "h_within_noise": bool(within),
            "headroom_gate": "low headroom (INCONCLUSIVE; arm comparison exploratory)" if within else "passed"}


def cmd_headroom(a):
    require_frozen()
    out = headroom()
    out["code_commit"] = git_head()
    write_json(OUT / "headroom.json", out)
    md = ["# Protocol 3 section 7 headroom gate (ASlib SAT11-HAND)", "",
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


def write_failure_report(out):
    """Protocol 3 KILL report (run_study.write_failure_report is SAT 2023-specific and writes the
    repository-root FAILURE_REPORT.md, which belongs to the first study)."""
    dec = out["decision_at_B"]
    txt = f"""# IC046 failure report (Protocol 3, ASlib SAT11-HAND, primary decision)

The pre-registered decision rule (PROTOCOL3_PREREG.md, section 9) gives **KILL** at the primary budget B = {out['primary_budget_s']!r} capped CPU-seconds.

- Headroom gate (section 7): h = {out['headroom']['h']:.6f}, threshold 0.0154: {out['headroom']['headroom_gate']}.
- Best same-objective baseline: {', '.join(dec['best_baseline_arms'])}, mean held-out max-over-U regret {dec['best_baseline_mean']:.6f}.
- Method M: mean held-out max-over-U regret {dec['M_mean']:.6f}.
- D = {dec['D']:.6f}, SE_D = {dec['SE_D']:.6f}, 3 x SE_D = {dec['three_SE_D']:.6f}; r = {dec['r']:.6f}.
- Reason: {dec['decision_reason']}.

In plain words: at equal capped CPU-seconds, the method did not reduce worst-case regret over the utility family by the pre-registered margin relative to the best simple procedure targeting the same objective. The claim under test is not supported on this dataset. This dataset was chosen after a headroom screen (PROTOCOL3_PREREG.md section 1). Details: `results/protocol3/PRIMARY.md`, `results/protocol3/primary.json`.
"""
    (OUT / "FAILURE_REPORT.md").write_text(txt)


def cmd_primary(a):
    require_frozen()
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
    out = {"protocol": "PROTOCOL3_PREREG.md (ASlib SAT11-HAND)", "code_commit": git_head(),
           "seeds": SEEDS, "mu_s": mu, "cpu_grid_s": grid, "primary_budget_s": B,
           "headroom": {k: hr[k] for k in ("h", "h_within_noise", "headroom_gate")},
           "decision_at_B": dec, "independent_recomputation": recheck,
           "arm_comparison_status": "rule" if passed else "exploratory (low headroom)",
           "counterfactual_if_gate_passed_not_the_decision": {k: cf[k] for k in ("decision", "decision_reason")} if not passed else None,
           "summary_per_arm_grid": summ, "snapshot_checks_vs_independent_runs": checks, "wall_seconds": wall,
           "records": recs}
    write_json(OUT / "primary.json", out)
    if dec["decision"] == "KILL":
        write_failure_report(out)
    j = PRIMARY_INDEX
    L = ["# Protocol 3 primary comparison (ASlib SAT11-HAND)", "",
         f"Code commit `{out['code_commit']}`. Seeds 0..99. Arms B1, B2, B3, M with ic046 defaults (sampling tie-break nmin, no epsilon target), N = 15. Metric: held-out max-over-U regret of the returned candidate. Budget: capped CPU-seconds; mu = {mu!r} s; primary B = {B!r} s. The dataset was chosen after a headroom screen (PROTOCOL3_PREREG.md section 1); this test is not blind to headroom.", "",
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
    require_frozen()
    train, _ = matrices()
    mu = budget.mean_capped_runtime(train)
    grid = cpu_grid(mu)
    out = {"label": "EXPLORATORY (PROTOCOL3_PREREG.md section 10); not part of the decision rule", "code_commit": git_head()}
    rc, cc, w1 = run_arms(("C1", "C2"), grid, "cpu_seconds", a.workers)
    out["context_arms_cpu_grid"] = {"grid_s": grid, "summary": run_study.table(rc, ("C1", "C2"), grid)[0], "checks": cc, "wall_seconds": w1}
    rgrid = [float(N * r) for r in RUNS_PER_CANDIDATE]
    allx = ("B1", "B2", "B3", "M", "C1", "C2")
    rr, cr, w2 = run_arms(allx, rgrid, "runs", a.workers)
    out["equal_runs_grid"] = {"grid_runs": rgrid, "summary": run_study.table(rr, allx, rgrid)[0], "checks": cr, "wall_seconds": w2}
    out["records_context_cpu"] = rc
    out["records_equal_runs"] = rr
    write_json(OUT / "exploratory.json", out)
    L = ["# EXPLORATORY results, Protocol 3 (ASlib SAT11-HAND): not part of the decision rule", "",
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
