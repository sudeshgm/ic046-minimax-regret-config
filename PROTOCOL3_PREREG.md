# IC046 Protocol 3 pre-registration: ASlib SAT11-HAND — **FROZEN**

## 0. Status and relation to the earlier studies
- This is a **new protocol**, not an addendum to `PREREG.md` or `PROTOCOL2_PREREG.md`. `PREREG.md` (frozen at commit `9ea64da95e2a00e655286f1b210f90a8e7d8b221`, sha256 `2bd9dd9ad3e59b8327a580ad412de8466b4aaa2cd65246aab088eb01632ce99e`) and `PROTOCOL2_PREREG.md` (frozen at commit `4b2fad8c5bdee89b1c0b06223cd0906c40ad9adb`) are unchanged and are not edited by this protocol.
- The SAT Competition 2023 decision (**INCONCLUSIVE (low headroom)**, `results/PRIMARY_SAT2023.md`) and the Protocol 2 decision on SAT Competition 2024 (**INCONCLUSIVE (low headroom)**, `results/protocol2/PRIMARY.md`) stand. Protocol 3 does not replace, revise or pool with either of them. The three outcomes are reported separately.
- Everything not restated here is taken verbatim from `PREREG.md` at the hash above; where this file states a value, this file governs Protocol 3 only.
- **This test is not blind to headroom** (section 1). Before this file was written, a headroom screen computed the analogue of the section 7 quantity on the full SAT11-HAND matrix and on two halves of it (section 1).
- Computed on the SAT11-HAND data by this protocol before freezing: only the section 6 validity checks (file hashes, layout, shape, censoring counts, split, mu, grid, B; `results/protocol3/VALIDITY.md`). During one validity run, per-solver counts of censored cells over the full 296-instance matrix were printed once (equivalently, each solver's mean step utility at c = 5000 s on the full matrix); they were removed from the record and are not used. No headroom value, no max-over-U regret, no per-utility best solver and no arm result (B1, B2, B3, M, C1, C2) has been computed by this protocol.

## 1. Dataset choice and selection disclosure
**The dataset was chosen after looking at headroom.** A screen of 35 public runtime matrices (1 Dec 2026) computed, for each, a proxy of the section 7 headroom h with `PREREG.md` section 4 U (rescaled by C/5000 when the cutoff C was not 5000 s; screen only) on the full matrix, on two halves from a different salt (`"ic046-p3-screen"`, not the section 3 salt), and over 200 instance bootstraps (share of bootstraps with h >= 0.0154). The screen code and notes are not part of this repository and are not used by Protocol 3; its splits are not used. On SAT11-HAND the screen gave **full h = 0, halves 0 / 0.028, bootstrap P(h >= 0.0154) = 0.18**, with 5 distinct per-utility winners.

Selection rule (stated after the screen, as it was applied): among the screened matrices, take the one with the highest bootstrap P(h >= 0.0154) whose runtimes are measured (not model predictions), whose licence is stated, and whose cutoff is 5000 s (so U needs no rescaling). SAT11-HAND has the highest P_boot of all 35 and meets the other conditions. It is still expected to end **INCONCLUSIVE (low headroom)** more likely than not.

All screened candidates (h_full / half A / half B / bootstrap P(h >= 0.0154); number of distinct per-utility winners) and why each other one was not chosen:

| # | Candidate | C (s) | Size | h_full | hA | hB | P_boot | Winners | Not chosen because |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ASlib SAT11-HAND | 5000 | 296 x 15 | 0 | 0 | 0.0279 | 0.18 | 5 | **chosen** |
| 2 | ASlib SAT15-INDU | 3600 | 300 x 28 | 0.0162 | 0 | 0.0027 | 0.10 | 3 | full h above the bar only under rescaled U; vanishes on both halves; U would need rescaling |
| 3 | ASlib SAT16-MAIN | 5000 | 274 x 25 | 0.0036 | 0 | 0 | 0.005 | 3 | h ~ 0 |
| 4 | ASlib SAT18-EXP | 5000 | 353 x 37 | 0 | 0.0039 | 0 | 0.015 | 3 | h ~ 0 |
| 5 | ASlib SAT11-INDU | 5000 | 300 x 18 | 0 | 0 | 0.0055 | 0.01 | 3 | h ~ 0 |
| 6 | ASlib MAXSAT15-PMS-INDU | 1800 | 601 x 29 | 0.0050 | 0 | 0 | 0 | 4 | h ~ 0; rescaled U |
| 7 | ASlib ASP-POTASSCO | 600 | 1294 x 11 | 0 | 0 | 0.0046 | 0.01 | 2 | h ~ 0; rescaled U |
| 8-31 | ASlib BNSL-2016, CPMP-2015, CSP-2010, CSP-MZN-2013, CSP-Minizinc-Time-2016, GLUHACK-2018, IPC2018, MAXSAT-PMS-2016, MAXSAT-WPMS-2016, MAXSAT12-PMS, MAXSAT19-UCMS, MIP-2016, PROTEUS-2014, QBF-2011, QBF-2014, QBF-2016, SAT03-16_INDU, SAT11-RAND, SAT12-ALL, SAT12-HAND, SAT12-INDU, SAT12-RAND, SAT20-MAIN, TSP-LION2015 (24 scenarios) | various | various | 0 | 0 | 0 | <= 0.01 | 1-5 | h = 0 on full matrix and both halves |
| 32 | SAT Competition 2022 main-seq | 5000 | 400 x 50 | 0 | 0 | 0 | 0.025 | 4 | h = 0 (and layout mismatch, `results/REPLICATION_SAT2022_LAYOUT.md`) |
| 33 | SAT Competition 2022 anni-seq | 5000 | 5355 x 28 | 0 | 0 | 0.0019 | 0 | 4 | h ~ 0 |
| 34 | ICAR CPLEX RCW, seed 520 | 10000 | 35640 x 2000 | 0 | 0 | 0.0129 | 0.017 (42 x 400 sub-panels) | 8 | runtimes are random-forest model predictions, not measured; licence unknown; N = 2000 would need a new grid or a config subsample |
| 35 | ICAR minisat_cnfuzzdd | 900 (not documented) | 20118 x 972 | 0 | 0 | 0 | 0 (sub-panels) | 5 | h = 0; cap undocumented |

Not screened: ICAR cplex_region (164 MB per seed; same model-prediction caveat), SAT Competition 2021 (download 404), and ASlib scenarios without a runtime measure or usable cap (OPENML-WEKA-2017, TTP-2016, CSP-Minizinc-Obj-2016, GRAPHS-2015, `*-ALGO` duplicates).

Consequences fixed now: the bar 0.0154 is not changed (section 7); the screen's values are not evidence for or against the claim; a GO here would be reported together with this disclosure.

## 2. Data
| Item | Value |
|---|---|
| Source | ASlib, https://github.com/coseal/aslib_data, scenario `SAT11-HAND`, commit `551b22beef8df17de59286b4822ef720e0aa4d6f` (2025-09-29), fetched from `https://raw.githubusercontent.com/coseal/aslib_data/551b22beef8df17de59286b4822ef720e0aa4d6f/<path>` |
| Files used | `SAT11-HAND/algorithm_runs.arff` (471,208 B, SHA-256 `8bdbd305e8f7c6bb337c546cff67a99a0dcbcae7ed95b2247808e375af1a7f8c`); `SAT11-HAND/description.txt` (7,208 B, `0e23dc6b70a69caac52b4bd1ff4746ea0dae2e9e52068cce70ff79029641a2f1`); `SAT11-HAND/readme.txt` (580 B, `182e2874eac98ff344532306fb5794f96cbfd4a153c1a88127144f9f83bc1b1c`); `README.md` (3,035 B, `03f1915ebf625383565577a439af6b1f6fe8cd44232bb2deeef669ab063206bf`; licence statement only). The whole scenario directory is about 828 KB; feature files, `cv.arff` and `ground_truth.arff` are not used |
| Layout | ARFF attributes `instance_id` (string), `repetition`, `algorithm`, `runtime`, `runstatus`; 4,440 rows; one repetition (1) per (instance, solver); no duplicate pairs |
| Instances | 296 unique `instance_id` strings (file paths, e.g. `./SAT11/crafted/...cnf`) |
| Candidates N | 15, index = order of `metainfo_algorithms` in `description.txt` (ASCII order), 0..14: CryptoMiniSat_Strange-Night2-st_fixed_, MPhaseSAT_2011-02-15, PicoSAT_941, QuteRSat_2011-05-12_fixed_, RestartSAT_B95, SAT07referencesolverminisat_SAT2007, SAT09referencesolverclasp_1.2.0-SAT09-32, SApperloT2010_2011-05-15_fixed_, Sol_2011-04-04, clasp_2.0-R4092-crafted, glucose_2, jMiniSat_2011, sathys_2011-04-01, sattime+_2011-03-02, sattime_2011-03-02 |
| Timeout T | 5000 s (`algorithm_cutoff_time: 5000` in `description.txt`) |
| Run status | `ok` 1,745 cells, `timeout` 2,695 cells (60.7%); no other status occurs. `readme.txt`: "the data do not distinguish between timeout, memout or crashes! the status file will only have ok or timeout!" Every `timeout` row stores runtime 5000. Largest `ok` runtime 4995.77 s; smallest 0.000999 s |
| Missing cells | 0 of 4,440 |
| Licence | GPLv3, stated in the repository `README.md`; the repository has no LICENSE file. Raw files are **never committed**; they are fetched by URL into the gitignored `data/aslib_sat11hand/` and checked against the SHA-256 values above. Only aggregates, the split (instance-name lists) and manifests are committed. |
| Source of the runs | SATzilla 2012 data (L. Xu, F. Hutter, H. Hoos, K. Leyton-Brown), solvers from SAT Competition 2011 and earlier; measured runtimes |

**Censoring.** Any cell whose `runstatus` is not `ok` is right-censored at 5000 s: the loader stores it as 10000, the `ic046` code for "not solved within 5000 s", so it is "not finished" at every captime k <= 5000 and has utility 0 under every u in U, identical to `PREREG.md` [CLOSED-A]. An `ok` cell with stored runtime r is finished at captime k iff r <= k. Timeouts, memouts and crashes cannot be told apart in this dataset; all are treated this way.

## 3. Split
Sort the 296 `instance_id` strings by the hex digest of SHA-256(instance_id + "ic046-p3") (UTF-8, ascending); the first 148 are train, the last 148 held-out. This is the `PREREG.md` section 6 / `PROTOCOL2_PREREG.md` section 3 rule with the salt `"ic046-p3"` (fixed here) and n = 296. The split is written to `split/protocol3_sat11hand_split.json`; sampling uses train only; evaluation uses the full held-out matrix (uncensored at 5000 s, except for the censoring the data already have).

## 4. Utility family, bounds, tie-breaks, arms (unchanged)
- U: `PREREG.md` section 4 [CLOSED-C], m = 10 (step c in {100, 300, 1000, 3000, 5000} s; truncated log-Laplace kappa_0 in {30, 100, 300, 1000, 3000} s, alpha = 1). T = 5000 s, so U is **not rescaled**.
- Bounds: `PREREG.md` [CLOSED-A] unchanged, delta = 0.05, rad(n) = sqrt(ln(2 N m n (n+1) / delta) / (2 n)) with N = 15 (the number of candidates of this dataset, as the formula defines), m = 10 (m = 1 in rad for C1, C2); L and Ub clipped to [0, 1], epsilon clipped to [0, 1]. Not unclipped, not loosened.
- Sampling tie-break: nmin, `PREREG.md` [CLOSED-E]. Choice ties: lowest index.
- Instance streams: `numpy.random.default_rng([s, i])` over {0..147}, seeds s = 0..99.
- Captime schedule (M, C1, C2): K = (100, 200, 400, 800, 1600, 3200, 5000) s, initial 100 s, `maybe_raise` as in [CLOSED-A].
- Same-objective baselines, always at captime T = 5000 s: **B1** Uniform (candidate t mod N), plug-in minimax-regret choice; **B2** successive elimination on the max-regret gap; **B3** Shang / Maximin-LUCB adaptation; all exactly as `PREREG.md` section 5.
- Method: **M** = MMR-COUP, `PREREG.md` section 2 and [CLOSED-A].
- Context arms **C1** (midpoint utility) and **C2** (captime-marginalised utility): exploratory only.

## 5. Budget
- mu = mean over the 148 x 15 train cells of y = min(runtime, 5000), a censored cell counted as 5000 (`ic046.budget.mean_capped_runtime` on the Protocol 3 train matrix).
- CPU-seconds grid = mu x N x {10, 20, 40, 80, 160, 320} with N = 15, computed as mu x (N x r), i.e. mu x {150, 300, 600, 1200, 2400, 4800}.
- **Primary budget B = mu x 15 x 80 = mu x 1200 = grid[3].**
- Recorded data description (`results/protocol3/validity.json`): **mu = 3369.316570455406 s**; grid = {505397.4855683109, 1010794.9711366218, 2021589.9422732436, 4043179.884546487, 8086359.769092974, 16172719.538185949} s; **B = 4043179.884546487 s**. mu and B are data descriptions, not results of the claim.
- Rationale from scale only (as [CLOSED-F]): at mu x 15 x r a uniform allocation at 5000 s takes about r runs per candidate, so B is about 80 draws (with replacement) per candidate out of 148 train instances.
- Budget rule as [CLOSED-A]: check before each run; take it iff cumulative cost < B; the last run may overshoot B. Cumulative CPU-seconds and runs are recorded.
- Equal-runs grid N x {10, ..., 320} = {150, 300, 600, 1200, 2400, 4800} runs: exploratory only.

## 6. Validity checks (failure means INVALID, not KILL)
1. The four files' SHA-256 and sizes equal section 2; `description.txt` states cutoff 5000 s and lists the 15 solvers in the section 2 order; README states GPLv3.
2. ARFF attributes as section 2; one repetition; no duplicate (instance, solver) pairs; 296 x 15 cells; unique instance names; 0 missing; runstatus only `ok` / `timeout`; no negative runtime; largest `ok` runtime < 5000; censored cells stored as 10000, censored at every captime and utility 0 under every u.
3. Split file reproduces from the section 3 rule; 148 / 148; disjoint and covering.
4. `ic046/` byte-identical to commit `b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4`; `PREREG.md`, `PROTOCOL2_PREREG.md`, their githash files, the SAT 2023 and Protocol 2 results and splits unchanged from `ac0834368d594618d74b3c156500b0cd07f6e8d8`; the full test suite passes.
5. SAT 2023 validity and headroom values reproduce `results/validity_sat2023.json` and `results/headroom.json` exactly; Protocol 2 headroom values reproduce `results/protocol2/headroom.json` exactly.
6. Grid equals mu x 15 x {10, ..., 320} and B equals grid[3] = mu x 1200.
Status: all checks run and **passed** (`results/protocol3/VALIDITY.md`). They are re-run after the freeze, before section 7; any failure then means INVALID.

## 7. Headroom gate (computed first, before any arm is compared; same definition)
On the held-out matrix: h = (lowest max-over-U regret among the per-u best fixed single-utility solvers) - (max-over-U regret of the full-data minimax-regret solver). **Within noise iff h < 0.0154.** The threshold 0.0154 = 3 x 0.0051 was piloted on SAT Competition 2023 (N = 42, `PREREG.md` [CLOSED-E]); it is **kept unchanged deliberately and not recalibrated** to this dataset, in Protocol 2 and here alike. Within noise means **INCONCLUSIVE (low headroom)**, not KILL, and the arm comparison is reported as exploratory.

## 8. Primary metric
Held-out max-over-U regret of the returned candidate at equal capped CPU-seconds, mean over seeds 0..99 with SE, at each grid budget; the decision uses B only.

## 9. Decision rule (`PROTOCOL2_PREREG.md` section 9, identical)
At B, best same-objective baseline = the arm among B1, B2, B3 with the lowest mean held-out max-over-U regret (exact ties: tied arms named, common mean used, per-seed values of the lowest-index tied arm). D = (regret of best same-objective baseline) - (regret of M); r = D / (regret of best same-objective baseline); SE_D = the 100-seed paired SE of (best baseline - M) at B, measured in this protocol's study.
- **GO**: headroom gate passed AND r >= 0.30 AND D >= 3 x SE_D.
- **KILL**: headroom gate passed AND (r < 0.10 OR D inside noise, i.e. D < 3 x SE_D).
- **INCONCLUSIVE**: headroom gate not passed (low headroom), OR 0.10 <= r < 0.30 with D >= 3 x SE_D.
The outcome is reported as the rule gives it. **A KILL is reported as KILL**, and a failure report is written to `results/protocol3/FAILURE_REPORT.md` (the repository-root `FAILURE_REPORT.md` belongs to the first study and is not overwritten). If the gate is not passed, the section 9 rule applied as if the gate had passed is reported as a labelled counterfactual, not as the decision.

## 10. Exploratory (not part of the rule)
C1, C2 on the CPU-seconds grid; equal-runs grid for all arms; runs per arm; per-family breakdown is not reported.

## 11. Code
- The package `ic046/` is used unchanged (identical to `b7f1df6` for `ic046/`). Its arms, bounds, sampler, utilities and evaluation take the candidate count and instance count from the matrix.
- New, Protocol-3-only code lives outside `ic046/`: `tools/protocol3.py` (fetch at the pinned commit + SHA-256 check, ARFF loader, non-`ok` -> 10000 censoring map, split with salt `"ic046-p3"`, grid mu x 15 x {10, ..., 320}, validity, headroom, primary, exploratory) writing to `results/protocol3/`; tests in `tests/test_protocol3.py`. It uses `tools/run_study.py` `table` and `decide` unchanged, calls `ic046.budget.mean_capped_runtime` but not `ic046.budget.cpu_grid` / `primary_cpu_budget` (those hard-code N = 42). The `headroom`, `primary` and `exploratory` subcommands refuse to run unless `PROTOCOL3_PREREG.githash` exists, this file is unchanged since that commit, and the validity record passed.
- CPU only; Python and package versions as `requirements-lock.txt`.

## 12. Freeze
**DRAFT.** This file is not frozen. It will be frozen by committing it as `PROTOCOL3_PREREG.md` on branch `cpu-agent` and recording that commit's hash in `PROTOCOL3_PREREG.githash`, before any headroom or arm result is computed. After the freeze it changes only through dated addenda (`PROTOCOL3_PREREG_ADDENDA.md`), and only for a real gap, not to fit a result.
