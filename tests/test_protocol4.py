"""Protocol 4 unit tests on synthetic data only (no study dataset is opened here)."""
import hashlib
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))


@pytest.fixture(scope="module")
def p4():
    import protocol4
    return protocol4


def _rand_matrix(rng, n=60, N=6):
    r = 10 ** rng.uniform(0, 4.2, size=(n, N))
    return np.where(r >= 5000, 10000.0, r)


def test_h_from_means_equals_evaluate_definition(p4):
    from ic046 import evaluate
    from ic046.utilities import default_family
    rng = np.random.default_rng(1)
    fam = default_family()
    for _ in range(20):
        M = _rand_matrix(rng)
        mr = evaluate.max_regret(M, fam)
        lowest = min(float(mr[evaluate.single_utility_best(M, u)]) for u in fam)
        h_ref = lowest - float(mr[evaluate.full_data_minimax_solver(M, fam)])
        assert p4.h_from_means(evaluate.expected_utilities(M, fam)) == pytest.approx(h_ref, abs=1e-15)
        assert p4.h_from_means(evaluate.expected_utilities(M, fam)) >= 0


def test_h_zero_when_one_solver_dominates(p4):
    from ic046 import evaluate
    M = np.array([[1.0, 50.0], [2.0, 10000.0], [3.0, 400.0]])
    assert p4.h_from_means(evaluate.expected_utilities(M)) == 0.0


def test_gate_deterministic_and_rule(p4):
    rng = np.random.default_rng(2)
    M = _rand_matrix(rng, 40, 5)
    g1 = p4.gate_values(M, "toy", n_boot=200)
    g2 = p4.gate_values(M, "toy", n_boot=200)
    assert g1 == g2
    assert g1["eligible"] == (g1["boot_P_h_ge_bar"] >= 0.5)
    assert p4.boot_seed("a") != p4.boot_seed("b")


def test_splits(p4):
    ids = [f"inst{i}" for i in range(301)]
    g = p4.gate_half(ids)
    key = lambda k: hashlib.sha256((ids[k] + "ic046-p4-gate").encode()).hexdigest()
    assert g == sorted(range(301), key=key)[:150]
    tr, ho = p4.seed_split(ids, 7)
    key7 = lambda k: hashlib.sha256((ids[k] + "ic046-p4-seed-7").encode()).hexdigest()
    o = sorted(range(301), key=key7)
    assert tr == o[:150] and ho == o[150:] and not set(tr) & set(ho) and len(tr) + len(ho) == 301
    assert p4.seed_split(ids, 7) == (tr, ho) and p4.seed_split(ids, 8) != (tr, ho)


def test_aslib_rule(p4):
    attrs = ["instance_id", "repetition", "algorithm", "PAR10", "runstatus"]
    rows = [["a", "1", "s1", "10.0", "ok"], ["a", "1", "s0", "50000.0", "timeout"],
            ["b", "1", "s1", "5000.5", "ok"], ["b", "1", "s0", "3.0", "crash"],
            ["b", "2", "s0", "1.0", "ok"], ["c", "1", "s0", "4999.0", "ok"], ["c", "1", "s1", "?", "ok"]]
    ids, M, sv = p4.aslib_matrix_from_rows(attrs, rows)
    assert ids == ["a", "b", "c"] and sv == ["s0", "s1"]
    assert M.tolist() == [[10000.0, 10.0], [10000.0, 10000.0], [4999.0, 10000.0]]
    with pytest.raises(p4.LayoutError):
        p4.aslib_matrix_from_rows(attrs, rows[:-1])          # missing cell (c, s1)
    with pytest.raises(p4.LayoutError):
        p4.aslib_matrix_from_rows(attrs, rows + [["a", "1", "s1", "1.0", "ok"]])   # duplicate


def test_auc(p4):
    assert p4.auc([1, 1, 1, 1, 1, 1]) == 1.0
    assert p4.auc([0, 1, 2, 3, 4, 5]) == pytest.approx(2.5)
    assert p4.auc([6, 0, 0, 0, 0, 0]) == pytest.approx(0.6)


def test_seed_count(p4):
    s1 = p4.seed_count(1)
    assert s1["n"] == math.ceil(((1.959963984540054 + 0.8416212335729143) * 0.0778 / 0.010) ** 2)
    assert s1["n"] == 476
    assert p4.seed_count(11)["n"] <= 1000 and p4.seed_count(0)["n"] == 0
    assert p4.seed_count(3)["n"] > s1["n"]


def test_holm(p4):
    h = p4.holm({"x": 0.008, "y": 0.012, "z": 0.5}, 0.025)
    assert h["reject"] == {"x": True, "y": True, "z": False}       # 0.008 <= 0.025/3, 0.012 <= 0.025/2
    assert h["adjusted"]["x"] == pytest.approx(0.024) and h["adjusted"]["y"] == pytest.approx(0.024)
    h1 = p4.holm({"x": 0.01, "y": 0.012, "z": 0.5}, 0.025)
    assert h1["reject"] == {"x": False, "y": False, "z": False}    # 0.01 > 0.025/3 stops the procedure
    h2 = p4.holm({"x": 0.009, "y": 0.03}, 0.025)
    assert h2["reject"] == {"x": True, "y": False}
    assert p4.holm({"x": 0.02}, 0.025)["reject"] == {"x": True}


def test_outcomes(p4):
    assert p4.dataset_outcome(False, 0.9) == "KILL"
    assert p4.dataset_outcome(True, 0.31) == "GO"
    assert p4.dataset_outcome(True, 0.05) == "KILL"
    assert p4.dataset_outcome(True, 0.2) == "INCONCLUSIVE"
    assert p4.dataset_outcome(True, None) == "INCONCLUSIVE"
    assert p4.overall({}) == "INCONCLUSIVE (no eligible dataset)"
    assert p4.overall({"a": "KILL", "b": "GO"}) == "GO"
    assert p4.overall({"a": "KILL", "b": "KILL"}) == "KILL"
    assert p4.overall({"a": "KILL", "b": "INCONCLUSIVE"}) == "INCONCLUSIVE"


def test_dataset_stats_synthetic(p4):
    from scipy import stats
    rng = np.random.default_rng(3)
    recs = []
    base = {"B1": 0.10, "B2": 0.10, "B3": 0.09, "C1": 0.095, "M": 0.07}
    for s in range(200):
        e = rng.normal(0, 0.01)
        recs.append({"seed": s, "floor": 0.05, "arms": {a: {"auc": m + e + rng.normal(0, 0.005)} for a, m in base.items()}})
    st = p4.dataset_stats(recs)
    assert st["best_comparator"] == "B3"
    d = np.array([r["arms"]["B3"]["auc"] - r["arms"]["M"]["auc"] for r in sorted(recs, key=lambda r: r["seed"])])
    assert st["D"] == pytest.approx(d.mean()) and st["SE_D"] == pytest.approx(d.std(ddof=1) / math.sqrt(200))
    assert st["p_one_sided"] == pytest.approx(stats.ttest_1samp(d, 0, alternative="greater").pvalue, rel=1e-9)
    m_b3 = np.mean([r["arms"]["B3"]["auc"] for r in recs])
    assert st["r"] == pytest.approx(st["D"] / (m_b3 - 0.05))


def test_run_seed_on_toy(p4, toy_matrix, monkeypatch):
    ids = [f"t{i}" for i in range(toy_matrix.shape[0])]
    monkeypatch.setitem(p4._LOADED, "toy", (ids, toy_matrix, [f"c{j}" for j in range(toy_matrix.shape[1])]))
    rec = p4.run_seed(("toy", 0))
    assert set(rec["arms"]) == {"B1", "B2", "B3", "C1", "M"}
    for a, v in rec["arms"].items():
        assert len(v["regret"]) == 6 and v["auc"] == pytest.approx(p4.auc(v["regret"]))
        assert all(x >= 0 for x in v["regret"])
    assert p4.run_seed(("toy", 0)) == rec


def test_freeze_guard(p4, tmp_path, monkeypatch):
    monkeypatch.setattr(p4, "PREREG_HASH", tmp_path / "none.githash")
    with pytest.raises(SystemExit):
        p4.require_frozen()
