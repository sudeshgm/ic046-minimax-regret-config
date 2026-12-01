# IC046 Protocol 4 pre-registration: train-only eligibility gate, fresh splits, AUC endpoint — **FROZEN**

## 0. Status and relation to the earlier studies
- This is a **new protocol**, not an addendum. It does not replace, revise or pool with `PREREG.md` (SAT Competition 2023, frozen `9ea64da`), `PROTOCOL2_PREREG.md` (SAT Competition 2024, frozen `4b2fad8`) or `PROTOCOL3_PREREG.md` (ASlib SAT11-HAND, frozen `16ac947`). None of those files or their results is edited.
- **All three earlier tests ended INCONCLUSIVE (low headroom), and in all three the decision rule applied as if the headroom gate had passed gives KILL** (labelled counterfactuals): SAT 2023 h = 0, D = -0.0071; SAT 2024 h = 0, D = +0.0179 < 3 SE_D = 0.0240; SAT11-HAND h = 0.0068, D = -0.0249.
- Protocol 4 changes the test design, not the method: (a) a dataset eligibility gate computed on train-side data only, (b) a fresh train / held-out split per seed with a one-sided test per dataset and Holm correction, seed count from a power calculation, (c) effect size r measured against reducible regret above a defined floor, (d) a pre-declared primary endpoint (area under the regret-vs-budget curve), (e) C1 as a binding comparator.
- Unchanged from `PREREG.md` (verbatim there): method M (MMR-COUP, section 2 and [CLOSED-A]); arms B1, B2, B3 (section 5) and C1 (midpoint-utility COUP, section 5); U ([CLOSED-C], m = 10, not rescaled); Hoeffding-Azuma bounds with delta = 0.05 and N = the candidate count of each dataset; [0, 1] clip of L, Ub and epsilon; nmin sampling tie-break ([CLOSED-E]); lowest-index choice ties; captime schedule K = (100, 200, 400, 800, 1600, 3200, 5000) s; T = 5000 s; censoring rule of [CLOSED-A] (a stored 10000 is not finished at any captime and has utility 0 under every u); instance streams `numpy.random.default_rng([s, i])` over the train rows of seed s; budget rule (check before each run; the last run may overshoot). Everything not restated here is as in `PREREG.md` at `9ea64da95e2a00e655286f1b210f90a8e7d8b221`; where this file states a value, it governs Protocol 4 only.
- **Out of scope:** any change to M's estimator, including a midpoint-censoring or pessimistic plug-in variant (that is a different method version). C2 is not run.
- **Not blind.** Every candidate dataset in section 2 has been examined before: full-matrix and half-matrix headroom screens, the three earlier held-out studies, and an instance-bootstrap re-analysis of the three earlier studies (which reported h = 0 on the earlier train halves of SAT 2023, SAT 2024 and SAT11-HAND). The planning SD in section 6 comes from committed per-seed records of the three earlier studies. Before this file was frozen, Protocol 4 computed on the candidate data only file hashes and layout facts (rows, repetitions, run-status counts, instance and solver counts, missing and duplicate cells, largest `ok` value; section 2); no headroom value, regret, solver ranking or arm result.

## 1. Claim under test
Unchanged (`PREREG.md` section 1): at equal capped CPU-seconds, MMR-COUP reaches lower held-out worst-case (max over U) regret than simple procedures that target the same objective, here also than single-utility COUP on the midpoint utility (C1).

## 2. Candidate datasets (fixed list, fixed order)
Rule: SAT Competition 2023 main track and SAT Competition 2024 main track (local, SHA-256-checked loaders), plus every ASlib scenario (github.com/coseal/aslib_data at commit `551b22beef8df17de59286b4822ef720e0aa4d6f`, GPLv3 per the repository README) whose performance type is runtime, whose `algorithm_cutoff_time` is exactly 5000 s (so U and the captime schedule apply unchanged; any other cutoff would need a rescaled U, which is a change of U), whose `algorithm_runs.arff` is below 50 MB, and which is not an `-ALGO` duplicate. Scenarios with other cutoffs are excluded for that reason (ASP-POTASSCO 600, BNSL-2016 7200, CPMP-2015 3600, CSP-MZN-2013 1800, CSP-Minizinc-Time-2016 1200, IPC2018 1800, MAXSAT-PMS-2016 1800, MAXSAT-WPMS-2016 1800, MAXSAT12-PMS 2100, MAXSAT15-PMS-INDU 1800, MAXSAT19-UCMS 3600, MIP-2016 7200, PROTEUS-2014 3600, QBF-2011 3600, QBF-2014 900, QBF-2016 1800, SAT12-ALL/HAND/INDU/RAND 1200, SAT15-INDU 3600, TSP-LION2015 3600); non-runtime scenarios are excluded (CSP-Minizinc-Obj-2016, GRAPHS-2015, OPENML-WEKA-2017, TTP-2016). SAT Competition 2022 and the ICAR matrices are not on the list.

| # | Dataset | Instances x N | Censored cells | Files (SHA-256) | Prior results (all non-blind) |
|---|---|---|---|---|---|
| 1 | sat2023 (SAT Competition 2023 main) | 400 x 42 | stored 10000 | zip `97083bfa320cb980d6943e6d1ae7ae4cd951ea8de5dc38b2598df84a4e3a2bb6`; `results_main_detailed.csv` `e8942e0b20002b4a055feda991deb17ebab5012fa6d8e5ce59b07ffdf3f7f55e` | Study 1: held-out h = 0, INCONCLUSIVE, counterfactual KILL; held-out bootstrap P(h >= 0.0154) = 0.014; earlier train-half h = 0 |
| 2 | sat2024 (SAT Competition 2024 main) | 400 x 14 | stored 10000 | as `PROTOCOL2_PREREG.md` section 2 | Protocol 2: held-out h = 0, INCONCLUSIVE, counterfactual KILL; bootstrap P = 0 (one solver best under all 10 utilities); earlier train-half h = 0 |
| 3 | aslib:CSP-2010 | 2024 x 2 | 792 timeout | arff `7652ca48c087a252ae8ce2cb2b1fa67b42fc0557e752f9a4902b3da84ad043a2`; description `16c3ecf475085418fb1a2f21168e8cfacc843ad05b48c7736eac2735f93c36ad` | screen: h full / halves 0 / 0 / 0, P_boot <= 0.01 |
| 4 | aslib:GLUHACK-2018 | 353 x 8 | 1551 timeout | arff `a0324b46fd0495a88c16e347052182ddcb7b6db83caaaedaaa05bfae85455269`; description `e2b4c302f2d3b081c87c45561fedbbf27e6127e855a7b6fa0acb88faf0e01347` | screen: 0 / 0 / 0, P_boot <= 0.01 |
| 5 | aslib:SAT03-16_INDU | 2000 x 10 | 4937 non-ok (timeout 4754, crash 146, other 36, memout 1); column `PAR10` | arff `feb701ba4f1391d0dbdbaf23fba69aecc3a01797cc6832ab9661b2e72e19ae4e`; description `01cd6c0e7fe76700333fc767aba63b8141946cbee63d4dfab9402e9d5e2cdadd` | screen: 0 / 0 / 0, P_boot <= 0.01 |
| 6 | aslib:SAT11-HAND | 296 x 15 | 2695 timeout | arff `8bdbd305e8f7c6bb337c546cff67a99a0dcbcae7ed95b2247808e375af1a7f8c`; description `0e23dc6b70a69caac52b4bd1ff4746ea0dae2e9e52068cce70ff79029641a2f1` | screen: 0 / 0 / 0.0279, P_boot 0.18; Protocol 3: held-out h = 0.0068, INCONCLUSIVE, counterfactual KILL; held-out bootstrap P = 0.07; train-half h = 0 |
| 7 | aslib:SAT11-INDU | 300 x 18 | 1797 timeout | arff `a5314349ce73459193d9bc87abb56a14a5b2287b8c90f4333f1c163c8b4af377`; description `42e6cb2f15138664699574d0fc6b092ea349937aba449b7611a8d50c3dbd6419` | screen: 0 / 0 / 0.0055, P_boot 0.01 |
| 8 | aslib:SAT11-RAND | 600 x 9 | 2565 timeout | arff `9f2c37f952f108d9ac3b1627413afabb744d4754883f0f83e66a8cba1e19470f`; description `5db852e2d725d2700cc182224ed57ba9ab4b037de433080c4589f2648f5916f6` | screen: 0 / 0 / 0, P_boot <= 0.01 |
| 9 | aslib:SAT16-MAIN | 274 x 25 | 3356 timeout (2 stored above 5000) | arff `3893c5eff7515ee3223620ab8653f1b3fa6c6862b98cba63d6bf99d9203baae4`; description `4ec88cb9812f91048f971529dd39cfce182f7ce1da301234df0d98bbb80bdad7` | screen: 0.0036 / 0 / 0, P_boot 0.005 |
| 10 | aslib:SAT18-EXP | 353 x 37 | 6681 timeout | arff `247f836b5f85f5104d9279731a4b506db985cddbc05723f26543b202d1ab4e07`; description `69dbbe46e69b51a344d5c79ee438071fe1de8f9b846437160403a1b9c812af39` | screen: 0 / 0.0039 / 0, P_boot 0.015 |
| 11 | aslib:SAT20-MAIN | 400 x 67 | 13845 non-ok (timeout 13423, crash 234, other 116, memout 72) | arff `0acfc06c0886d0ceab9eb21823fdf87bdad77af867a9a9481eae35b1285b395e`; description `42433c7119304669fcc598c46fdd2a3d90355548324a333f47331b660c62fd72` | screen: 0 / 0 / 0, P_boot <= 0.01 |

"Screen" = the 1 Dec 2026 35-matrix headroom screen disclosed in `PROTOCOL3_PREREG.md` section 1 (full matrix / two halves of another salt / share of 200 full-matrix bootstraps with h >= 0.0154). All ASlib layouts checked: one repetition only, no missing or duplicate (instance, solver) cells, largest `ok` value < 5000 s.

**ASlib loading rule.** Rows with repetition 1 only. The fourth attribute is the performance column (`runtime`, or `PAR10` for SAT03-16_INDU, where `ok` rows hold the runtime). A cell is the stored value iff `runstatus` is `ok` and the value is <= 5000; every other cell (timeout, memout, crash, other, not_applicable, `?`, or an `ok` value above 5000) is stored as 10000, i.e. right-censored at 5000 s. Candidates are the algorithm names in ASCII order (index 0..N-1); instances are the `instance_id` strings. A missing or duplicate cell makes the dataset not usable.
**SAT 2023 / 2024:** loaders as in `PREREG.md` (solver order of `split/data_manifest.json`) and `PROTOCOL2_PREREG.md` section 2; instance ids are the instance hashes.
Raw files are fetched by URL into the gitignored `data/` and never committed. A dataset whose files or layout fail the section 7 checks is reported as not usable and is not eligible; this does not make the protocol INVALID.

## 3. Eligibility gate (train-side data only; computed before any arm)
- **Gate half.** For each usable dataset with n instances: sort instance ids by the hex digest of SHA-256(id + "ic046-p4-gate") (UTF-8, ascending) and take the first floor(n/2). The gate uses only these rows.
- **Statistic.** h on a matrix = (lowest max-over-U regret among the per-u best fixed single-utility solvers) - (max-over-U regret of the minimax-regret solver), the `PREREG.md` section 7 definition, with lowest-index ties.
- **Bootstrap.** B_boot = 2000 resamples of the gate-half rows with replacement (size floor(n/2)), drawn with `numpy.random.default_rng(int(SHA-256("ic046-p4-gate-boot:" + dataset_id)[:16 hex], 16))`, where dataset_id is the name in section 2 column 2 (e.g. `aslib:SAT11-HAND`).
- **Rule: eligible iff P_boot(h >= 0.0154) >= 0.5**, i.e. headroom at the frozen [CLOSED-E] bar is more likely than not under instance resampling of train-side data. Justification: the bar 0.0154 is kept unchanged (no recalibration, so the gate is not tuned to these data), the bootstrap puts the uncertainty in instance units, which is the noise h actually has, and 0.5 asks for headroom to be the typical case rather than a tail event. The median rule (median >= 0.0154) is reported alongside but is not the rule.
- **If no dataset is eligible, the Protocol 4 outcome is INCONCLUSIVE (no eligible dataset).** No arm is run and the protocol stops.
- Disclosure: the gate half overlaps the per-seed held-out sets of section 5 (every instance is held out in some seeds). The gate only decides eligibility; it uses no arm output.

## 4. Primary endpoint (fixed now)
For one seed and one arm: held-out max-over-U regret of the returned candidate at each of the 6 budgets of the seed's CPU-seconds grid (section 5), and **AUC = (0.5 g_0 + g_1 + g_2 + g_3 + g_4 + 0.5 g_5) / 5**, the trapezoid area under the regret curve over log2(budget) (the grid points are equally spaced in log2), divided by its width, i.e. the mean regret over the log-budget range. Justification: the claim is anytime; earlier studies showed effects changing sign across budgets, so a single budget point would make the outcome depend on one arbitrary choice, and the AUC weighs all budgets of the pre-declared grid equally on a log scale. The small-budget point (grid index 1, mu x N x 20) and every single budget are exploratory.

## 5. Splits, budgets, runs
- **Fresh split per seed.** For seed s on a dataset with n instances: sort ids by the hex digest of SHA-256(id + "ic046-p4-seed-" + str(s)) (UTF-8, ascending); the first floor(n/2) rows are train, the rest held-out. Sampling uses that seed's train rows only (instance streams `default_rng([s, i])` over them); evaluation uses that seed's full held-out matrix.
- **Budget grid per seed.** mu_s = mean over that seed's train cells of min(runtime, 5000) with a stored 10000 counted as 5000 (`ic046.budget.mean_capped_runtime`); grid_s = mu_s x (N x r) for r in (10, 20, 40, 80, 160, 320). Budget unit: capped CPU-seconds.
- **Arms.** B1, B2, B3, C1, M with `ic046` defaults (nmin, no epsilon target), each run once per seed to grid_s[5] with checkpoints grid_s[0..4] (a checkpoint snapshot equals an independent run at that budget).
- **Floor.** floor_s = held-out max-over-U regret of the train minimax-regret solver of seed s (argmin over candidates of max-over-U regret computed on that seed's full train matrix, lowest index on ties): the value every same-objective arm returns as its budget grows without bound.

## 6. Seed count (fixed now; computed after the gate, before any arm)
- K = number of eligible datasets. **n = min(1000, max(100, ceil(((z_(1 - 0.025/K) + z_0.80) x sigma / delta)^2)))**, the same n for every eligible dataset.
- delta = **0.010** (pre-declared effect size in AUC regret units): 0.30 x 0.035, the typical reducible regret (best same-objective baseline minus floor) observed at the primary budget in the three earlier studies (about 0.035, 0.044 and 0.035), rounded down.
- sigma = **0.0778** = 1.5 x 0.0518, where 0.0518 is the largest per-seed SD of (comparator AUC - M AUC) over B1, B2, B3, C1 in the committed records of the three earlier studies (SAT 2024, B1; SAT 2023 max 0.0310, SAT11-HAND max 0.0277), computed with the section 4 AUC; the factor 1.5 allows for the extra spread of fresh splits (the earlier studies used one fixed split).
- Power: 80% for a one-sided test at level 0.025 / K (Holm's first step, the worst case). Resulting n: K = 1: 476; 2: 576; 3: 634; 4: 675; 5: 707; 6: 733; 7: 755; 8: 775; 9: 791; 10: 806; 11: 820.
- **Cap: 1000 seeds per dataset.** Cost basis: about 1 s of wall time per (dataset, seed) for five arms on 8 cores at N = 42 (from the earlier SAT 2023 runs), growing roughly with N^2; with all 11 datasets eligible at n = 820 this is about 3 h on 8 cores, the compute limit of this protocol. The cap does not bind for K <= 11.
- Seeds are 0..n-1.

## 7. Validity checks (run after the freeze, before the gate; protocol-level failure means INVALID, not KILL)
1. Every candidate's files equal the SHA-256 values of section 2 and its loader passes the layout checks (no missing / duplicate cell, no stored value in [5000, 10000), above 10000 or negative, unique ids, ASlib cutoff 5000 s); a dataset failing these is "not usable" (not INVALID).
2. A stored 10000 is censored at every captime.
3. `ic046/` byte-identical to `b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4`; the earlier preregistrations, githash files, results, splits and `tools/run_study.py`, `tools/protocol2.py`, `tools/protocol3.py` unchanged from `8c02285c317cebb0cebc9ea08ed6612afb8b3749`; the full test suite passes.
4. The SAT 2023 validity and headroom values, the Protocol 2 headroom values and the Protocol 3 headroom values reproduce their committed files exactly.

## 8. Test and effect size per eligible dataset
- Comparators: B1, B2, B3, C1. **Best comparator** = the one with the lowest mean AUC over the n seeds (exact ties: order B1, B2, B3, C1).
- d_s = AUC_s(best comparator) - AUC_s(M); positive means M is better. D = mean of d_s; SE_D = SD(d_s) / sqrt(n).
- **Test:** one-sided paired t-test of mean(d_s) > 0, p = P(T_(n-1) >= D / SE_D); if SE_D = 0, p = 0 when D > 0 and p = 1 otherwise. **Holm** across the K eligible datasets at family-wise level 0.025 (sort p ascending; reject while p_(j) <= 0.025 / (K - j + 1); ties in p in section 2 order). "Holm-significant" = rejected by this procedure.
- **Effect size:** reducible regret R = mean AUC(best comparator) - mean floor_s; **r = D / R** if R > 0; r is undefined if R <= 0.

## 9. Decision rule
Per eligible dataset:
- **GO**: Holm-significant AND r >= 0.30.
- **KILL**: not Holm-significant, OR r < 0.10.
- **INCONCLUSIVE**: Holm-significant AND (0.10 <= r < 0.30, or r undefined).
Protocol outcome:
- No eligible dataset: **INCONCLUSIVE (no eligible dataset)**.
- **GO** if at least one eligible dataset is GO; **KILL** if every eligible dataset is KILL; otherwise **INCONCLUSIVE**.
The outcome is reported as the rule gives it. **A KILL is stated as KILL**, and `results/protocol4/FAILURE_REPORT.md` is written.

## 10. Exploratory (not part of the rule)
Per dataset: mean regret per arm at each grid budget; the small-budget point (index 1); runs and CPU-seconds per arm; the gate's median rule.

## 11. Code and outputs
`tools/protocol4.py` (subcommands `validity`, `gate`, `arms`, `decide`) and `tests/test_protocol4.py` (synthetic data only); outputs in `results/protocol4/` (`VALIDITY.*`, `GATE.md` / `gate.json`, `arms.json`, `DECISION.md` / `decision.json`, and `FAILURE_REPORT.md` on KILL). `ic046/` and `tools/run_study.py` are used unchanged. `gate`, `arms` and `decide` refuse to run unless `PROTOCOL4_PREREG.githash` exists, this file is unchanged since that commit, and validity passed; `arms` refuses to run when no dataset is eligible. CPU only; versions as `requirements-lock.txt` (scipy for the t distribution).

## 12. Freeze
Frozen on 1 Dec 2026 by committing this file alone as `PROTOCOL4_PREREG.md` on branch `cpu-agent`; that commit's hash is recorded in `PROTOCOL4_PREREG.githash`. After the freeze it is not edited.
