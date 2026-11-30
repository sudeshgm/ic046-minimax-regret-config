"""Load the stored runtime matrix and the train / held-out split.

Raw CSVs live in the gitignored data/ directory (see tools/fetch_data.py).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = REPO_ROOT / "data" / "sc2023-detailed-results" / "results_main_detailed.csv"
SPLIT_JSON = REPO_ROOT / "split" / "instance_split.json"
MANIFEST_JSON = REPO_ROOT / "split" / "data_manifest.json"

TIMEOUT_S = 5000.0
STORED_UNSOLVED = 10000.0


def solver_names() -> list[str]:
    return json.loads(MANIFEST_JSON.read_text())["solver_names"]


def load_split() -> tuple[list[str], list[str]]:
    d = json.loads(SPLIT_JSON.read_text())
    return list(d["train_hashes"]), list(d["heldout_hashes"])


def load_matrices(csv_path: Path | str = DEFAULT_CSV) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Return (train, heldout, solvers): runtime matrices (instances x solvers)
    with rows in split-file order and columns in manifest order.

    Values are stored runtimes in seconds; 10000 means "not solved within 5000 s".
    """
    df = pd.read_csv(csv_path)
    solvers = solver_names()
    df = df.set_index("hash")
    train_h, held_h = load_split()
    tr = df.loc[train_h, solvers].to_numpy(dtype=float)
    ho = df.loc[held_h, solvers].to_numpy(dtype=float)
    for m in (tr, ho):
        if np.isnan(m).any():
            raise ValueError("missing runtime cell")
        bad = (m != STORED_UNSOLVED) & (m >= TIMEOUT_S)
        if bad.any():
            raise ValueError("runtime >= 5000 s that is not the stored 10000 code")
    return tr, ho, solvers
