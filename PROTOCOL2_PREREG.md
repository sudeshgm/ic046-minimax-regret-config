# IC046 Protocol 2 pre-registration: SAT Competition 2024 main track — **FROZEN**

## 0. Status and relation to the first study
- This is a **new protocol**, not an addendum to `PREREG.md`. `PREREG.md` (frozen at commit `9ea64da95e2a00e655286f1b210f90a8e7d8b221`, sha256 `2bd9dd9ad3e59b8327a580ad412de8466b4aaa2cd65246aab088eb01632ce99e`) is unchanged and is not edited by this protocol.
- The SAT Competition 2023 decision stands: **INCONCLUSIVE (low headroom)** (`results/PRIMARY_SAT2023.md`). Protocol 2 does not replace, revise or pool with it. The two outcomes are reported separately.
- The SAT 2022 file is not used (its layout does not match; `results/REPLICATION_SAT2022_LAYOUT.md`).
- Everything not restated here is taken verbatim from `PREREG.md` at the hash above; where this file states a value, this file governs Protocol 2 only.
- At the time this file is written, no headroom value, no max-over-U regret, no per-utility best solver, no ranking of solvers and no arm result (B1, B2, B3, M, C1, C2) has been computed on the 2024 data. Only the file layout, shape, timeout, sentinel and missing-cell checks below were done.

## 1. Dataset choice (rule fixed before the data were opened)
Rule: exclude SAT 2023 (decided) and SAT 2022 (layout mismatch); take the first SAT Competition main-track detailed-results file, in the order 2024, 2025, 2021, 2020, 2019, whose layout matches the 2023 file (a main-track detailed CSV comparable to `results_main_detailed.csv`; an instance-id column usable by the split rule; unsolved stored as a documented sentinel; no missing cells the loader cannot handle), judged on layout, licence and size only. SAT 2024 matched first, so it is the dataset; later years were not examined.

## 2. Data
| Item | Value |
|---|---|
| Source | https://satcompetition.github.io/2024/downloads/detailed_results.zip, linked as "detailed results" from https://satcompetition.github.io/2024/index.html |
| Zip size | 86,068 B (equal to the HTTP Content-Length) |
| Zip SHA-256 | `dfdf1d515fc95e95d3b76f907a2ce67932af1f8905f90c3dd7f743ea6c2b751a` |
| Main-track file | `detailed_main.csv` (60,069 B, SHA-256 `a00f623691e3aa4e10adc85ee0d15b63fbaa25a3cef9c5787d81650ea9d821c6`); other members `detailed_cloud.csv`, `detailed_nolimits.csv`, `detailed_parallel.csv` are not used |
| Columns | `hash`, 14 solver columns, `vresult` (same non-solver columns as 2023; no separate instance-metadata file is needed) |
| Instances | 400 rows, 400 unique 32-hex-character instance hashes (4 hashes also occur in the 2023 file; they are kept, since the rule is applied to this file alone) |
| Candidates N | 14: AMSAT, AMSAT_RGC, BreakID-Kissat, CaDiCaL, Cadical_ESA, IsaSAT, Kissat_MAB-DC, Kissat_MAB_Binary, Kissat_MAB_ESA, hCaD-bva, hCaD-pbva, hKis-bva, hKis-pbva, kissat-sc2024 (index = CSV column order, 0..13) |
| Timeout T | 5000 s ("the time limit will be 5000 seconds", https://satcompetition.github.io/2024/tracks.html, main track) |
| Sentinel | 10000 = not solved within 5000 s (PAR-2 code, as in 2023); no stored value lies in [5000, 10000) or above 10000 |
| Missing cells | 0 of 5,600 |
| Licence | **Not stated** for the results (no licence text on the 2024 pages; the site repository has no licence file). The 2024 benchmark instances on Zenodo (doi:10.5281/zenodo.13379892) are CC-BY-4.0, but instances are not used. Raw CSV and zip files are **never committed**; they are fetched by URL into the gitignored `data/` and checked against the SHA-256 above. Only aggregates, the split (hash lists) and manifests are committed. |

**Censoring.** Identical to `PREREG.md` [CLOSED-A]: a stored 10000 is "not finished" at every captime k <= 5000 and has utility 0 under every u in U; a stored runtime r is finished at captime k iff r <= k.

## 3. Split
Sort the 400 instance hashes by the hex digest of SHA-256(instance_hash + "ic046") (UTF-8, ascending); the first 200 are train, the last 200 held-out. This is the `PREREG.md` section 6 rule applied unchanged (n = 400). The split is written to `split/protocol2_sat2024_split.json` before any other computation; sampling uses train only; evaluation uses the full held-out matrix (uncensored at 5000 s).

## 4. Utility family, bounds, tie-breaks, arms (unchanged)
- U: `PREREG.md` section 4 [CLOSED-C], m = 10 (step c in {100, 300, 1000, 3000, 5000} s; truncated log-Laplace kappa_0 in {30, 100, 300, 1000, 3000} s, alpha = 1).
- Bounds: `PREREG.md` [CLOSED-A] unchanged, delta = 0.05, rad(n) = sqrt(ln(2 N m n (n+1) / delta) / (2 n)) with N = 14 (the number of candidates of this dataset, as the formula defines), m = 10 (m = 1 in rad for C1, C2); L and Ub clipped to [0, 1], epsilon clipped to [0, 1]. Not unclipped, not loosened.
- Sampling tie-break: nmin, `PREREG.md` [CLOSED-E]. Choice ties: lowest index.
- Instance streams: `numpy.random.default_rng([s, i])` over {0..199}, seeds s = 0..99.
- Captime schedule (M, C1, C2): K = (100, 200, 400, 800, 1600, 3200, 5000) s, initial 100 s, `maybe_raise` as in [CLOSED-A]. T = 5000 s, so the frozen schedule applies unchanged.
- Same-objective baselines, always at captime T = 5000 s: **B1** Uniform (candidate t mod N), plug-in minimax-regret choice; **B2** successive elimination on the max-regret gap; **B3** Shang / Maximin-LUCB adaptation; all exactly as `PREREG.md` section 5.
- Method: **M** = MMR-COUP, `PREREG.md` section 2 and [CLOSED-A].
- Context arms **C1** (midpoint utility) and **C2** (captime-marginalised utility): exploratory only.

## 5. Budget (fixed now, before mu is known)
- mu = mean over the 200 x 14 train cells of y = min(runtime, 5000), a stored 10000 counted as 5000 (`ic046.budget.mean_capped_runtime` on the Protocol 2 train matrix).
- CPU-seconds grid = mu x N x {10, 20, 40, 80, 160, 320} with N = 14, i.e. mu x {140, 280, 560, 1120, 2240, 4480}.
- **Primary budget B = mu x 14 x 80 = mu x 1120.**
- Budget rule as [CLOSED-A]: check before each run; take it iff cumulative cost < B; the last run may overshoot B. Cumulative CPU-seconds and runs are recorded.
- Equal-runs grid N x {10, ..., 320} = {140, 280, 560, 1120, 2240, 4480} runs: exploratory only.
- mu and B are data descriptions recorded in the validity record; they are not results of the claim.

## 6. Validity checks (run first; failure means INVALID, not KILL)
1. Zip and `detailed_main.csv` SHA-256 equal section 2; 400 x 14 cells; 0 missing; no value in [5000, 10000) or > 10000; stored 10000 censored at every captime and utility 0 under every u.
2. Split file reproduces from the section 3 rule; 200/200; disjoint.
3. `ic046/` byte-identical to commit `b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4`; the full test suite passes.
4. SAT 2023 path unchanged: re-running the SAT 2023 validity and headroom computation with the default loader reproduces `results/validity_sat2023.json` and `results/headroom.json` values exactly.
5. Grid equals mu x 14 x {10, ..., 320} and B equals grid[3].

## 7. Headroom gate (computed first, before any arm is compared; same definition)
On the held-out matrix: h = (lowest max-over-U regret among the per-u best fixed single-utility solvers) - (max-over-U regret of the full-data minimax-regret solver). **Within noise iff h < 0.0154** (the frozen [CLOSED-E] threshold, not recalibrated to the new data). Within noise means **INCONCLUSIVE (low headroom)**, not KILL, and the arm comparison is reported as exploratory.

## 8. Primary metric
Held-out max-over-U regret of the returned candidate at equal capped CPU-seconds, mean over seeds 0..99 with SE, at each grid budget; the decision uses B only.

## 9. Decision rule (`PREREG.md` section 10, unchanged in substance)
At B, best same-objective baseline = the arm among B1, B2, B3 with the lowest mean held-out max-over-U regret (exact ties: tied arms named, common mean used, per-seed values of the lowest-index tied arm). D = (regret of best same-objective baseline) - (regret of M); r = D / (regret of best same-objective baseline); SE_D = the 100-seed paired SE of (best baseline - M) at B, measured in this protocol's study.
- **GO**: headroom gate passed AND r >= 0.30 AND D >= 3 x SE_D.
- **KILL**: headroom gate passed AND (r < 0.10 OR D inside noise, i.e. D < 3 x SE_D).
- **INCONCLUSIVE**: headroom gate not passed (low headroom), OR 0.10 <= r < 0.30 with D >= 3 x SE_D.
The outcome is reported as the rule gives it, including INCONCLUSIVE.

## 10. Exploratory (not part of the rule)
C1, C2 on the CPU-seconds grid; equal-runs grid for all arms; runs per arm; per-family breakdown is not available (no instance-metadata file is used).

## 11. Code
- The package `ic046/` is used unchanged (as at `0388e77b137b2db1bd1e8b199ca4b8c3d113480d`, identical to `b7f1df6` for `ic046/`). Its arms, bounds, sampler, utilities and evaluation take the candidate count from the matrix.
- New, Protocol-2-only code lives outside `ic046/`: `tools/protocol2.py` (fetch + SHA-256 check, loader for `detailed_main.csv` with the Protocol 2 split and solver list, grid mu x 14 x {10, ..., 320}, validity, headroom, primary, exploratory) writing to `results/protocol2/`. It calls `ic046.budget.mean_capped_runtime` but not `ic046.budget.cpu_grid` / `primary_cpu_budget` (those hard-code N = 42 for SAT 2023). It does not change the SAT 2023 loader, the SAT 2023 results, or the decision code; check 6.4 tests this.
- CPU only; Python and package versions as `requirements-lock.txt`.

## 12. Freeze
Drafted and frozen 30 Nov 2026 by committing this file on branch `cpu-agent`. The hash of that commit is recorded in `PROTOCOL2_PREREG.githash`. After the freeze this file changes only through dated addenda (`PROTOCOL2_PREREG_ADDENDA.md`), and only for a real gap, not to fit a result. No open items remain.

This file is committed as `PROTOCOL2_PREREG.md` on branch `cpu-agent`, and its commit hash recorded in `PROTOCOL2_PREREG.githash`, before any validity-check value other than those in section 2, and before any headroom or arm result, is computed. No open items remain.
