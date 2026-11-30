# IC046 pre-registration: **DRAFT, NOT FROZEN**

Items marked **[OPEN]** must be resolved, and this file committed as `PREREG.md` on branch `cpu-agent` with its git hash recorded in `PREREG.githash`, before any real result is computed. No experimental number appears in this draft.

## 1. Question and claim under test
Claim: an anytime, epsilon-certified, COUP-style configuration procedure that shares capped runtime samples across a family U of utilities, and directs sampling at the pair that defines the worst-case regret, reaches lower worst-case (max over U) regret at equal numbers of runs than simple procedures that target the same objective.

The objective (minimise over candidates the maximum over U of regret) is not new (Shang et al., arXiv:2010.08061). The contribution under test is the **censored-runtime / captime / anytime-epsilon** version of it for algorithm configuration: samples are runtimes capped at a captime, one capped sample informs every utility in U, and the procedure must choose captimes as well as candidates.

## 2. Method (MMR-COUP)
1. Candidates: the finite set of 42 main-track solvers (algorithm selection as a finite-configuration special case). An infinite-configuration-space version is a later stage, not part of this test.
2. Sampling: a run is (candidate, instance drawn uniformly with replacement from the training instances, captime k). It returns min(runtime, k) and whether it finished. Replay from the stored runtime matrix; no solver is executed.
3. Bounds: for each candidate i and utility u in U, anytime confidence bounds on E[u(runtime_i)] valid for all u simultaneously (the construction, and how censoring at k restricts which u are informed, is fixed in **[OPEN-A]**).
4. Selection rule: empirical minimax-regret candidate i* = argmin_i max_u (max_j mu_j(u) - mu_i(u)); challenger = the (j, u) that defines i*'s worst-case regret under optimistic bounds; sample both (LUCB at the defining pair, as in Maximin-LUCB, arXiv:1602.04676), doubling captime when the bounds at the defining u are limited by censoring.
5. Output at any time: i* and an upper bound epsilon_t on its max-over-U regret.

**[OPEN-A]** Write the exact bound (concentration inequality, union over U and over time, censoring rule) and the captime schedule as pseudo-code before freeze; implement from this description only (no third-party code without a compatible licence; see `GATES.md`).

## 3. How this differs from prior work (to be kept up to date)
- **Shang, Shao & Qian, arXiv:2010.08061**: fixed-confidence identification of the arm with the minimum l_inf norm of relative losses (min over arms of max over scenarios of regret) with shared vector samples, lower bound and D-tracking. Theory only, asymptotic, no censoring, no captimes, no anytime epsilon guarantee, no configuration.
- **Garivier, Kaufmann & Koolen, arXiv:1602.04676 (COLT 2016), Maximin-LUCB**: the LUCB-at-the-defining-pair sampling template, for maximin action identification without censoring.
- **Graham et al., arXiv:2510.14683 (AAAI 2026)**: utilitarian configuration for one utility; robustness to the utility only as post-hoc regret-versus-utility-parameter analysis on the same SAT Competition 2023 data.
- **COUP and related**: arXiv:2405.18246, 2310.20401, 2205.13028 (the last handles an unknown captime by marginalising over a prior, which yields a single utility).
- **[OPEN-B]** One further title (an EJOR 2025 anytime algorithm-portfolio paper) was seen by title only; open it and state its relation before freeze.

## 4. Utility family U
Step utilities u_k(t) = 1[t <= k] for k in {100, 300, 1000, 3000, 5000} s, plus log-Laplace-type utilities over a scale grid. **[OPEN-C]** Fix the log-Laplace form and grid (all utilities must depend only on runtimes <= 5000 s; see `DATA.md`).

## 5. Arms (equal run budgets)
Same-objective baselines (the GO test is against the best of these):
- **B1 Uniform**: round-robin sampling at the maximal captime, plug-in minimax-regret choice.
- **B2 Successive elimination** on the max-regret gap.
- **B3 Shang / Maximin-LUCB adaptation**: their sampling rule with fixed captime 5000 s (no shared-captime logic).
Context only (optimise a different objective, so beating them on worst-case regret is not evidence):
- **C1** COUP-like LUCB on a midpoint utility.
- **C2** COUP on the captime-marginalised utility.
Method:
- **M** MMR-COUP (section 2).

## 6. Data and split
SAT Competition 2023 main track, 400 instances x 42 solvers (`DATA.md`). Instances are split 200 train / 200 held-out by sorting on SHA-256(instance hash + "ic046") and taking the first 200 as train. Sampling uses train instances only; regret is evaluated on held-out instances with the full held-out matrix (uncensored at 5000 s).
**[OPEN-D]** Name the second dataset (candidates: detailed results of another SAT Competition year in the same format; ACLib or CPLEX runtime data), with URL, size and licence status, before freeze. The second dataset is a replication; the primary decision uses SAT 2023.

## 7. Headroom gate (computed first, before any arm is compared)
On the held-out matrix, compute (a) the max-over-U regret of the best fixed single-utility solver for each u, and (b) the max-over-U regret of the full-data minimax-regret solver. If the full-data minimax-regret solver's worst-case regret is within noise of the best fixed solver's (noise defined in **[OPEN-E]**), the outcome is **INCONCLUSIVE (low headroom)**, not a KILL, and the arm comparison is reported as exploratory.

## 8. Validity checks (failure means INVALID, not KILL)
- Zip SHA-256 equals `97083bfa...a3e2bb6`; 400 x 42 runtime cells, no missing value; stored 10000 handled as censored.
- Replay sampler unit tests: capped sample equals min(runtime, k); finish flag correct; with infinite budget every arm returns the full-data minimax-regret solver.
- Seeds 0..99; identical instance-draw streams across arms for a given seed where the arm design allows.

## 9. Primary metric
Held-out max-over-U regret of the returned candidate, at each budget on a pre-set grid of total runs (**[OPEN-F]**: fix the grid, e.g. log-spaced, and which budget is primary), mean over 100 seeds with its standard error (SE).

## 10. Decision rules
Let D = (regret of best same-objective baseline) - (regret of M) at the primary budget, relative cut r = D / (regret of best same-objective baseline).
- **GO**: headroom gate passed AND r >= 0.30 AND D >= 3 x the 100-seed SE of the difference.
- **KILL**: headroom gate passed AND (r < 0.10 OR D inside noise, i.e. D < 3 x SE).
- **INCONCLUSIVE**: headroom gate not passed (low headroom), or 0.10 <= r < 0.30 with D >= 3 x SE.
- **[OPEN-E]** Recalibrate the 30% / 10% bars and define "within noise" from the measured seed spread of a pilot that uses baselines only (no method arm), recorded before freeze. The pilot result is a noise estimate, not a result of the claim.

## 11. Theory statement
**[OPEN-G]** The earlier conjecture that the guarantee over U costs only a log|U| factor in samples over single-utility COUP is withdrawn as stated. Before freeze, either replace it by a precise epsilon-based worst-case bound (including the captime needed to cover the whole U) or drop it. The experiment gives empirical evidence only.

## 12. Exploratory (not part of the rule)
Context arms C1, C2; per-family breakdown; other tracks in the zip.

## 13. Compute and reproducibility
CPU only, replay from a 150 KB matrix; no solver runs, no GPU. Python 3.13, numpy, scipy, pandas (versions pinned in `requirements-lock.txt` on `cpu-agent`).
