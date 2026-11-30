"""Protocol 2 (SAT Competition 2024) bookkeeping, split rule, grid, and the section 6.4
SAT 2023 reproduction."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

ZIP = REPO / "data" / "sc2024-detailed_results.zip"
SAT2023 = REPO / "data" / "sc2023-detailed-results.zip"
need2024 = pytest.mark.skipif(not ZIP.exists(), reason="SAT 2024 zip not present")
need2023 = pytest.mark.skipif(not SAT2023.exists(), reason="SAT 2023 data not present")


@pytest.fixture(scope="module")
def p2():
    import protocol2
    return protocol2


def test_split_rule_on_synthetic_hashes(p2):
    hs = [f"h{i:03d}" for i in range(400)]
    tr, ho = p2.split_rule(hs)
    key = lambda h: hashlib.sha256((h + "ic046").encode()).hexdigest()
    order = sorted(hs, key=key)
    assert tr == order[:200] and ho == order[200:]
    assert not set(tr) & set(ho) and len(tr) == len(ho) == 200
    assert p2.split_rule(list(reversed(hs))) == (tr, ho)


def test_grid_rule(p2):
    mu = 2194.0767905782145
    g = p2.cpu_grid(mu)
    assert g == [mu * k for k in (140, 280, 560, 1120, 2240, 4480)]
    assert g[p2.PRIMARY_INDEX] == mu * 1120
    assert p2.N == 14 and len(p2.SOLVERS) == 14


def test_recompute_decision_matches_rule(p2):
    import run_study
    rng = np.random.default_rng(0)
    grid = [1.0, 2.0]
    recs = []
    base = {"B1": 0.10, "B2": 0.10, "B3": 0.12, "M": 0.05}
    for arm, m in base.items():
        for s in p2.SEEDS:
            v = m + 0.01 * rng.standard_normal()
            for b in grid:
                recs.append({"arm": arm, "seed": s, "budget": b, "choice": 0, "n_runs": 1, "cpu_seconds": 1.0,
                             "heldout_max_regret": float(v)})
    summ, reg = run_study.table(recs, p2.RULE_ARMS, grid)
    for passed in (True, False):
        d = run_study.decide(summ, reg, grid, grid[1], passed)
        mine = p2.recompute_decision(recs, grid[1], passed)
        assert mine["decision"] == d["decision"]
        assert mine["D"] == pytest.approx(d["D"], abs=1e-12)
        assert mine["SE_D"] == pytest.approx(d["SE_D"], abs=1e-12)


@need2024
def test_split_file_reproduces(p2):
    df = p2.raw_frame()
    tr, ho = p2.load_split()
    assert (tr, ho) == p2.split_rule(list(df["hash"]))
    assert len(tr) == len(ho) == 200 and not set(tr) & set(ho)


@need2024
def test_sat2024_layout(p2):
    import io, zipfile
    zb = ZIP.read_bytes()
    assert hashlib.sha256(zb).hexdigest() == p2.ZIP_SHA and len(zb) == p2.ZIP_BYTES
    cb = zipfile.ZipFile(io.BytesIO(zb)).read(p2.MAIN)
    assert hashlib.sha256(cb).hexdigest() == p2.MAIN_SHA and len(cb) == p2.MAIN_BYTES
    df = p2.raw_frame()
    assert list(df.columns) == ["hash"] + p2.SOLVERS + ["vresult"]
    M = df[p2.SOLVERS].to_numpy(float)
    assert M.shape == (400, 14) and df["hash"].nunique() == 400 and not np.isnan(M).any()
    assert not (((M >= 5000) & (M != 10000)) | (M > 10000)).any()
    tr, ho = p2.matrices()
    assert tr.shape == ho.shape == (200, 14)


@need2023
def test_sat2023_reproduction_exact(p2):
    r = p2.sat2023_reproduction()
    assert r["all_equal"], r
