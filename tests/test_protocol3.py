"""Protocol 3 (ASlib SAT11-HAND) bookkeeping: ARFF loader, censoring map, split rule, grid,
decision recomputation and the freeze guard. No headroom value or arm result is computed here."""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

ARFF = REPO / "data" / "aslib_sat11hand" / "algorithm_runs.arff"
need_data = pytest.mark.skipif(not ARFF.exists(), reason="SAT11-HAND data not present")


@pytest.fixture(scope="module")
def p3():
    import protocol3
    return protocol3


TOY_ARFF = """% comment
@RELATION ALGORITHM_RUNS_TOY

@ATTRIBUTE instance_id STRING
@ATTRIBUTE repetition NUMERIC
@ATTRIBUTE algorithm STRING
@ATTRIBUTE runtime NUMERIC
@ATTRIBUTE runstatus {ok , timeout , memout , not_applicable , crash , other}

@DATA
a.cnf,1,s0,12.5,ok
a.cnf,1,s1,5000,timeout
b.cnf,1,s0,4999.9,ok
b.cnf,1,s1,3.0,crash
"""


def test_parse_arff_toy(p3):
    attrs, rows = p3.parse_arff(TOY_ARFF)
    assert attrs == ["instance_id", "repetition", "algorithm", "runtime", "runstatus"]
    assert rows[0] == ["a.cnf", "1", "s0", "12.5", "ok"] and len(rows) == 4


def test_parse_arff_rejects_bad_rows(p3):
    with pytest.raises(ValueError):
        p3.parse_arff(TOY_ARFF + "c.cnf,1,s0,1.0\n")
    with pytest.raises(ValueError):
        p3.parse_arff(TOY_ARFF + "'c,d.cnf',1,s0,1.0,ok\n")


def test_non_ok_is_censored_at_5000(p3, monkeypatch):
    from ic046.sampler import capped_sample
    _, rows = p3.parse_arff(TOY_ARFF)
    runs = [dict(zip(["instance_id", "repetition", "algorithm", "runtime", "runstatus"], r)) for r in rows]
    monkeypatch.setattr(p3, "SOLVERS", ["s0", "s1"])
    monkeypatch.setattr(p3, "N", 2)
    M = p3.to_matrix(runs, ["a.cnf", "b.cnf"])
    assert M.tolist() == [[12.5, 10000.0], [4999.9, 10000.0]]
    for k in (100, 1600, 5000):
        assert capped_sample(M[0, 1], k) == (float(k), False)
        assert capped_sample(M[1, 1], k) == (float(k), False)
    assert capped_sample(M[1, 0], 5000) == (4999.9, True)


def test_split_rule_on_synthetic_names(p3):
    hs = [f"./x/inst{i:03d}.cnf" for i in range(296)]
    tr, ho = p3.split_rule(hs)
    key = lambda h: hashlib.sha256((h + "ic046-p3").encode()).hexdigest()
    order = sorted(hs, key=key)
    assert tr == order[:148] and ho == order[148:]
    assert not set(tr) & set(ho) and len(tr) == len(ho) == 148
    assert p3.split_rule(list(reversed(hs))) == (tr, ho)
    assert p3.SALT == "ic046-p3"


def test_grid_rule(p3):
    mu = 3123.456789
    g = p3.cpu_grid(mu)
    assert g == [mu * k for k in (150, 300, 600, 1200, 2400, 4800)]
    assert g[p3.PRIMARY_INDEX] == mu * 1200
    assert p3.N == 15 and len(p3.SOLVERS) == 15 and len(set(p3.SOLVERS)) == 15


def test_recompute_decision_matches_rule(p3):
    import run_study
    rng = np.random.default_rng(0)
    grid = [1.0, 2.0]
    recs = []
    base = {"B1": 0.10, "B2": 0.10, "B3": 0.12, "M": 0.05}
    for arm, m in base.items():
        for s in p3.SEEDS:
            v = m + 0.01 * rng.standard_normal()
            for b in grid:
                recs.append({"arm": arm, "seed": s, "budget": b, "choice": 0, "n_runs": 1, "cpu_seconds": 1.0,
                             "heldout_max_regret": float(v)})
    summ, reg = run_study.table(recs, p3.RULE_ARMS, grid)
    for passed in (True, False):
        d = run_study.decide(summ, reg, grid, grid[1], passed)
        mine = p3.recompute_decision(recs, grid[1], passed)
        assert mine["decision"] == d["decision"]
        assert mine["D"] == pytest.approx(d["D"], abs=1e-12)
        assert mine["SE_D"] == pytest.approx(d["SE_D"], abs=1e-12)


def test_freeze_guard_refuses_without_githash(p3, tmp_path, monkeypatch):
    monkeypatch.setattr(p3, "PREREG_HASH", tmp_path / "missing.githash")
    with pytest.raises(SystemExit):
        p3.require_frozen()


@need_data
def test_files_and_layout(p3):
    for name, (_, sha, nbytes) in p3.FILES.items():
        b = (p3.DATA_DIR / name).read_bytes()
        assert hashlib.sha256(b).hexdigest() == sha and len(b) == nbytes, name
    c = p3.describe(p3.runs_table())
    assert c["shape"] == [296, 15] and c["unique_instance_names"] and c["algorithms_ok"]
    assert c["missing_cells"] == 0 and c["duplicate_instance_algorithm_pairs"] == 0 and c["repetitions"] == ["1"]
    assert set(c["runstatus_counts"]) <= {"ok", "timeout"}
    assert c["max_uncensored_below_cutoff"] and c["negative_runtimes"] == 0
    assert c["n_censored_cells"] == c["runstatus_counts"].get("timeout", 0)


@need_data
def test_split_file_reproduces(p3):
    tr, ho = p3.load_split()
    assert (tr, ho) == p3.split_rule(p3.instance_ids(p3.runs_table()))
    assert len(tr) == len(ho) == 148 and not set(tr) & set(ho)
    a, b = p3.matrices()
    assert a.shape == b.shape == (148, 15) and not np.isnan(a).any() and not np.isnan(b).any()
