# Run plan and environment pins

## Environment
Python 3.13, numpy 2.x, scipy 1.18, pandas 3.0 (pin exact versions in `requirements-lock.txt`). CPU only.

## Order of work (all on branch `cpu-agent`; `main` is not pushed to)
1. **Data:** `tools/fetch_data.py` downloads the zip from the URL in `DATA.md` to a local, uncommitted path and checks the SHA-256. Commit only the instance split (list of instance hashes) and counts.
2. **Resolve open items** in `PREREG_DRAFT.md`: [OPEN-A] bound and captime schedule (pseudo-code), [OPEN-B] the EJOR 2025 title, [OPEN-C] utility family, [OPEN-D] second dataset named, [OPEN-F] budget grid, [OPEN-G] theory statement replaced or dropped.
3. **Code and unit tests:** replay sampler, utility family, arms B1, B2, B3, C1, C2, M, written from the descriptions in `PREREG_DRAFT.md` (no third-party code without a compatible licence). Tests in `tests/` (validity checks of section 8).
4. **Noise pilot ([OPEN-E]):** baselines only (B1-B3), 100 seeds, to measure the seed SE and set the noise bars. No method arm is run.
5. **Freeze:** commit `PREREG.md` (from the draft, open items closed) and record its hash in `PREREG.githash`.
6. **Headroom gate** (section 7), then the primary comparison (sections 9-10), then the second dataset as replication.
7. Report GO / KILL / INCONCLUSIVE exactly as section 10 defines, with commit hashes.

## Rules
- Pre-registration frozen before any real result.
- Kill rules applied as written; a KILL is reported plainly.
- Raw competition files are not committed.
