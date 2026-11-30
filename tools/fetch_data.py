#!/usr/bin/env python3
"""Fetch the SAT Competition 2023 detailed-results zip to a local, uncommitted
path and verify its SHA-256 against DATA.md.

Raw CSVs and the zip are never committed (see .gitignore). Default destination
is <repo>/data/, which is gitignored.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
URL = (
    "https://satcompetition.github.io/2023/downloads/"
    "sc2023-detailed-results.zip"
)
EXPECTED_SHA256 = (
    "97083bfa320cb980d6943e6d1ae7ae4cd951ea8de5dc38b2598df84a4e3a2bb6"
)
EXPECTED_BYTES = 169_245


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--dest",
        type=Path,
        default=REPO_ROOT / "data",
        help="Uncommitted directory for the zip and its extracted CSVs.",
    )
    p.add_argument(
        "--url",
        default=URL,
        help="Zip URL (default: the URL recorded in DATA.md).",
    )
    args = p.parse_args()

    dest: Path = args.dest
    dest.mkdir(parents=True, exist_ok=True)
    zip_path = dest / "sc2023-detailed-results.zip"

    if zip_path.exists() and sha256_file(zip_path) == EXPECTED_SHA256:
        print(f"already present and SHA-256 matches: {zip_path}")
    else:
        tmp = zip_path.with_suffix(".zip.partial")
        urllib.request.urlretrieve(args.url, tmp)
        digest = sha256_file(tmp)
        size = tmp.stat().st_size
        if digest != EXPECTED_SHA256:
            tmp.unlink(missing_ok=True)
            print(
                f"SHA-256 mismatch: got {digest}, expected {EXPECTED_SHA256}",
                file=sys.stderr,
            )
            return 1
        if size != EXPECTED_BYTES:
            print(f"warning: size {size} B != recorded {EXPECTED_BYTES} B", file=sys.stderr)
        tmp.replace(zip_path)
        print(f"fetched {zip_path} ({size} B)")
        print(f"SHA-256 OK: {digest}")

    extract_dir = dest / "sc2023-detailed-results"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(extract_dir)
        names = zf.namelist()
    print(f"extracted {len(names)} files to {extract_dir}:")
    for n in names:
        print(f"  {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
