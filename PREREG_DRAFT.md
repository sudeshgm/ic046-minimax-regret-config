# IC046 pre-registration: **DRAFT, NOT FROZEN**

Items marked **[OPEN]** must be resolved, and this file committed as `PREREG.md` on branch `cpu-agent` with its git hash recorded in `PREREG.githash`, before any real result is computed. Items marked **[CLOSED-X]** record the resolution of a former open item; they remain part of the draft and may still be revised before freeze. This file is not frozen. No experimental number appears in this draft; the only numbers from runs are the labelled baselines-only noise estimates in [OPEN-E], which are not results of the claim.

## 1. Question and claim under test
Claim: an anytime, epsilon-certified, COUP-style configuration procedure that shares capped runtime samples across a family U of utilities, and directs sampling at the pair that defines the worst-case regret, reaches lower worst-case (max over U) regret at equal capped CPU-seconds than simple procedures that target the same objective.

The objective (minimise over candidates the maximum over U of regret) is not new (Shang, Shao & Qian, arXiv:2010.08061; the maximin sampling template is Garivier, Kaufmann & Koolen, Maximin-LUCB, arXiv:1602.04676). The contribution under test is the **censored-runtime / captime / anytime-epsilon** version of it for algorithm configuration: samples are runtimes capped at a captime, one capped sample informs every utility in U (exactly or as an interval), and the procedure must choose captimes as well as candidates.

## 2. Method (MMR-COUP)
1. Candidates: the finite set of N = 42 main-track solvers (algorithm selection as a finite-configuration special case). An infinite-configuration-space version is a later stage, not part of this test.
2. Sampling: a run is (candidate, instance drawn uniformly with replacement from the training instances, captime k). It returns min(runtime, k) and whether it finished. Replay from the stored runtime matrix; no solver is executed.
3. Bounds: for each candidate i and utility u in U, anytime confidence bounds on E[u(runtime_i)] valid for all i, all u and all times simultaneously ([CLOSED-A]).
4. Selection rule: empirical minimax-regret candidate i* = argmin_i max_u (max_j mu_j(u) - mu_i(u)); its defining pair = the (j, u) that defines i*'s worst-case regret under optimistic bounds; sample i*, j and the LUCB challenger (as in Maximin-LUCB, arXiv:1602.04676), raising a candidate's captime when the bounds at its defining u are limited by censoring rather than by sample size.
5. Output at any time: i* and an upper bound epsilon_t on its max-over-U regret.

### [CLOSED-A] Exact bound and captime schedule (pseudo-code; implementation follows this text only)

**Notation.** Candidates i = 1..N (N = 42). Training instances: the 200 train hashes of `split/instance_split.json`, in file order, indexed x = 0..199. Stored runtime M[x, i] in seconds; M[x, i] = 10000 means "not solved within 5000 s". U = {u_1, ..., u_m}, m = |U| = 10 (section 4). Every u in U is non-increasing, maps [0, inf) into [0, 1], and satisfies u(t) = 0 for all t > 5000 s, so u(T) is a function of the capped sample at 5000 s (min(T, 5000) and the finish flag) only. Confidence level delta = 0.05 for every arm.

**Censoring value.** For u in U and captime k define the censoring value ubar_u(k) := sup_{t > k} u(t) (= lim of u(t) as t decreases to k). For a step utility u_c(t) = 1[t <= c]: ubar(k) = 1[k < c]. For a truncated log-Laplace utility (section 4): ubar(k) = u(k) for k < 5000 and 0 for k >= 5000.

**One run.** Run candidate i on instance x at captime k (k <= 5000):
```
r        = M[x, i]
finished = (r <= k) and (r != 10000)
y        = r if finished else k            # capped sample = min(r, k) when finished, else k
for each u in U:
    if finished: a(u) = b(u) = u(y)        # exact utility
    else:        a(u) = 0 ; b(u) = ubar_u(k)   # u(T) is only known to lie in [0, ubar_u(k)]
```
**Censoring / informativeness rule.** A run censored at k point-identifies u(T) (a(u) = b(u)) iff ubar_u(k) = 0, i.e. iff u is identically 0 on (k, inf). The point-identified set is P(k) = {u_c : c <= k} for k < 5000 (step utilities with threshold at or below the captime; no truncated log-Laplace utility), and P(5000) = U. A finished run point-identifies every u. For u not in P(k), a censored run contributes the interval [0, ubar_u(k)], used pessimistically in the lower bound and optimistically in the upper bound.

**Statistics.** For each candidate i: n_i = number of runs of i; for each u: A_i(u) = sum of a(u), B_i(u) = sum of b(u) over i's runs.

**Concentration inequality (Hoeffding-Azuma, anytime by a union over sample counts).**
```
rad(n) = sqrt( ln( 2 * N * m * n * (n + 1) / delta ) / (2 * n) )      for n >= 1
L_i(u) = max(0, A_i(u)/n_i - rad(n_i))   ;  L_i(u) = 0 if n_i = 0
Ub_i(u) = min(1, B_i(u)/n_i + rad(n_i))  ;  Ub_i(u) = 1 if n_i = 0
muhat_i(u) = (A_i(u) + B_i(u)) / (2 n_i) ;  muhat_i(u) = 1/2 if n_i = 0
```
Justification. (i) Utilities lie in [0, 1]. (ii) Captimes are chosen adaptively, so the endpoints a, b are not i.i.d.; but the instance of the s-th run of i is drawn independently of the past and the captime is fixed before the draw, so E[a_s | past] <= mu_i(u) <= E[b_s | past], and a_s - E[a_s | past] is a bounded martingale difference with range 1. The Azuma-Hoeffding inequality gives P(mean(a) - mean E[a | past] > r) <= exp(-2 n r^2), and the same for b on the other side. (iii) Union over 2 sides, N candidates, m utilities and every count n = 1, 2, ... with weights delta / (2 N m n (n+1)) (sum over n of 1/(n(n+1)) = 1) gives the radius above. Hence the good event E = {for all i, u, t: L_i(u) <= mu_i(u) <= Ub_i(u)} has P(E) >= 1 - delta, where mu_i(u) = E_x[u(M[x, i])] over the uniform distribution on the 200 train instances. Hoeffding is chosen over empirical Bernstein because the step utilities are Bernoulli with means far from 0 and 1 for most solvers, where the variance gain is small, and because Bernstein bounds for interval-valued, adaptively censored observations need extra variance terms and log factors that complicate the anytime union without a clear gain at n <= a few hundred runs per candidate.

**Regret bounds.** With j ranging over all N candidates (including i):
```
Rhat_i(u)  = max_j muhat_j(u) - muhat_i(u)
Rup_i(u)   = max(0, max_j Ub_j(u) - L_i(u))        # optimistic (worst-case) regret
Rlo_i(u)   = max(0, max_j L_j(u) - Ub_i(u))        # pessimistic-for-the-challenger lower bound
MRhat_i = max_u Rhat_i(u) ; MRup_i = max_u Rup_i(u) ; MRlo_i = max_u Rlo_i(u)
```
On E, Rlo_i(u) <= R_i(u) := max_j mu_j(u) - mu_i(u) <= Rup_i(u) for all i, u, t.

**Captime schedule.** Per-candidate captime k_i, non-decreasing, from the doubling schedule K = (100, 200, 400, 800, 1600, 3200, 5000) s; initial k_i = 100. Censoring slack of i at u: cs_i(u) = (B_i(u) - A_i(u)) / n_i (0 if n_i = 0); this is the part of the width of [L_i(u), Ub_i(u)] that is due to censoring, the rest being 2 rad(n_i).
```
maybe_raise(i, v):   # v = the utility that defines i's role in the current round
    if k_i < 5000 and n_i >= 1 and cs_i(v) > rad(n_i):
        k_i = next value of K after k_i
```

**M (MMR-COUP), one round** (istar and all other ties broken by lowest index; remaining sampling ties for jstar and s go to the fewest-sampled candidate, then the lowest index, see [OPEN-E]; a run is skipped once the budget is exhausted):
```
istar = argmin_i MRhat_i
cstar = argmax_u Rup_istar(u)                 # u defining istar's optimistic worst-case regret
jstar = argmax_j Ub_j(cstar); among tied max Ub prefer j != istar, then fewest n_j, then lowest index
for i != istar: c_i = argmax_u Rup_i(u)
s     = argmin_{i != istar} Rlo_i(c_i); remaining ties: fewest n_i, then lowest index   # Maximin-LUCB challenger
Q     = unique ordered list of (candidate, defining utility): (istar, cstar), (jstar, cstar), (s, c_s)
for (q, v) in Q:
    maybe_raise(q, v)
    run q at captime k_q on the next instance of q's instance stream; update n_q, A_q, B_q
output at any time: istar and epsilon_t = MRup_istar  (clipped to [0, 1])
```
M has no stopping rule other than the budget (an optional stop when epsilon_t <= epsilon_target is allowed in code but not used in the study).

**Budget unit (primary): capped CPU-seconds.** The cost of a run is its capped sample y (finished: the stored runtime; censored: the captime k); a finished run is never charged 5000 s. An arm with budget B checks before each run and takes the run iff its cumulative cost is < B, even if that run takes the total above B; the last run may therefore exceed B slightly. The actual cumulative CPU-seconds and the number of runs are recorded for every arm. Arms B1-B3 run at 5000 s and pay the full y of every run; M's shorter captimes cost less per run, which is the intended difference under this unit. A run-count budget (each run counted as 1) is supported for the exploratory equal-runs report (section 12) and for tests.

**Instance streams.** For seed s and candidate i, the instance stream is the sequence of uniform draws from {0..199} produced by `numpy.random.default_rng([s, i])`. The n-th run of candidate i uses the n-th element of that stream in every arm, so arms share instance draws per candidate for a given seed (common random numbers). This holds for all arms.

## 3. How this differs from prior work (to be kept up to date)
- **Shang, Shao & Qian, arXiv:2010.08061** ("Stochastic Bandits with Vector Losses: Minimizing l-infinity-Norm of Relative Losses"): fixed-confidence identification of the arm with the minimum l_inf norm of relative losses (min over arms of max over scenarios of regret) with shared vector samples, lower bound and D-tracking. Theory only, asymptotic, no censoring, no captimes, no anytime epsilon guarantee, no configuration. The objective of IC046 is theirs.
- **Garivier, Kaufmann & Koolen, arXiv:1602.04676 (COLT 2016), Maximin-LUCB**: the LUCB-at-the-defining-pair sampling template, for maximin action identification without censoring. Arm B3 transplants its rule; M adds the competitor that defines the worst-case regret and the captime schedule.
- **Graham, Rojas Velez & Leyton-Brown, arXiv:2510.14683 (AAAI 2026)**: utilitarian configuration for one utility; robustness to the utility only as post-hoc regret-versus-utility-parameter analysis on the same SAT Competition 2023 data.
- **COUP and related**: Graham & Leyton-Brown, arXiv:2405.18246; Graham, Leyton-Brown & Roughgarden, arXiv:2310.20401 and arXiv:2205.13028 (the last derives utilities from captime distributions; an unknown captime is handled by marginalising a step utility over a prior, which yields a single utility).
- **[CLOSED-B] Schede, E. & Tierney, K., "A method for the automated configuration of anytime portfolios of algorithms", European Journal of Operational Research 329(2):577-590, 2026 (online 25 July 2025), doi:10.1016/j.ejor.2025.07.024 (open access, CC BY 4.0 per Crossref).** It configures *anytime optimisation algorithms* (algorithms that return improving solutions over time) and outputs a *portfolio* that assigns different parameter configurations to different runtime cutoffs, using a cost-sensitive learned model to terminate unpromising configurations early and two MIP formulations to discard configurations and to build the portfolio. Relation: it addresses uncertainty about the runtime budget by a per-cutoff portfolio (which requires the cutoff to be known when the algorithm is launched), whereas IC046 returns a single configuration that is robust over a utility family when the utility is not known at launch. From the material read (abstract, highlights, bibliographic record) it uses neither a minimax-regret objective over a utility family, nor confidence bounds on censored runtimes, nor an anytime epsilon certificate; "anytime" there refers to the target algorithms, not to the configuration procedure. The full text was not read (see the note in `GATES.md`); this statement is to be re-checked against the full text before freeze.

## 4. Utility family U ([CLOSED-C])
U has m = 10 members, all mapping [0, inf) into [0, 1], non-increasing, with u(t) = 0 for t > 5000, so each u depends on the runtime only through the capped sample at 5000 s (min(t, 5000) and the finish flag; for the truncated log-Laplace members, through min(t, 5000) alone). A stored 10000 gives utility 0 under every u.
- Step utilities: u_c(t) = 1[t <= c] for c in {100, 300, 1000, 3000, 5000} s.
- Truncated log-Laplace utilities, kappa_0 in {30, 100, 300, 1000, 3000} s, alpha = 1. Following arXiv:2205.13028 (also used with alpha = 1 in arXiv:2310.20401 and arXiv:2405.18246), the log-Laplace utility u_LL(t; kappa_0, alpha) = 1 - (1/2)(t/kappa_0)^alpha for t < kappa_0 and (1/2)(kappa_0/t)^alpha otherwise is the survival function 1 - F_K(t) of a log-Laplace captime distribution K, i.e. a step utility marginalised over that captime prior. Here the captime prior is truncated to (0, 5000] (no captime above the competition timeout), which gives
  u_TLL(t; kappa_0) = 1 - F_K(min(t, 5000)) / F_K(5000), with F_K(c) = (1/2)(c/kappa_0) for c < kappa_0 and 1 - (1/2)(kappa_0/c) for c >= kappa_0.
  Equivalently u_TLL(t) = (u_LL(min(t,5000)) - u_LL(5000)) / (1 - u_LL(5000)). It equals 1 at t = 0, decreases strictly on [0, 5000], equals 0 for t >= 5000, and lies in [0, 1].
- The capped-scale form of arXiv:2510.14683 (u = 1 below kappa_0, log-linear to 0 at kappa_1) is noted for comparison and not used, to keep every member of U a mixture of step utilities with thresholds <= 5000 s.

## 5. Arms (at equal capped CPU-seconds; the budget is checked before each run as in [CLOSED-A], and an arm may stop earlier)
All arms use delta = 0.05, the bounds of [CLOSED-A] (with m = 1 in rad for the single-utility arms C1, C2), the instance streams of [CLOSED-A]. The returned choice and all non-sampling ties are broken by lowest index; remaining sampling ties for B3's challenger s and for M's jstar and s go to the fewest-sampled candidate, then the lowest index (see [OPEN-E]).
Same-objective baselines (the GO test is against the best of these):
- **B1 Uniform**: run candidate (t mod N) at captime 5000 s for t = 0, 1, ...; return argmin_i MRhat_i (plug-in minimax-regret choice; all samples exact).
- **B2 Successive elimination** on the max-regret gap: active set S = all candidates; each round runs every i in S once (index order) at 5000 s; after a complete round remove every i in S with MRlo_i > min_{i' in S} MRup_i' (regret bounds use all N candidates' statistics, including eliminated ones, whose bounds stay valid); stop if |S| = 1; return argmin_{i in S} MRhat_i.
- **B3 Shang / Maximin-LUCB adaptation**: each round compute istar and the challenger s exactly as in M and run istar and s (unique) at fixed captime 5000 s; no defining-competitor run and no captime logic; return istar.
Context only (optimise a different objective, so beating them on worst-case regret is not evidence):
- **C1** COUP-like LUCB on the midpoint utility w_mid(t) = (1/m) sum_{u in U} u(t) (ubar_mid = mean of ubar_u): each round h = argmax_i muhat_i(w), l = argmax_{i != h} Ub_i(w); for q in (h, l): maybe_raise(q, w), run q at k_q (schedule K, initial 100 s); return h.
- **C2** COUP on the captime-marginalised utility: the step utility marginalised over a uniform prior on the step captimes of U, w_marg(t) = (1/5) sum_{c in {100,300,1000,3000,5000}} 1[t <= c] (arXiv:2205.13028, Example 3.5: score = E_t[1 - F_K(t)]); same LUCB and captime rule as C1; return h.
Method:
- **M** MMR-COUP (section 2, [CLOSED-A]).

## 6. Data and split
SAT Competition 2023 main track, 400 instances x 42 solvers (`DATA.md`). Instances are split 200 train / 200 held-out by sorting on SHA-256(instance hash + "ic046") and taking the first 200 as train. Sampling uses train instances only; regret is evaluated on held-out instances with the full held-out matrix (uncensored at 5000 s).
**[CLOSED-D] Second dataset (replication only; not downloaded):** SAT Competition 2022 detailed results, https://satcompetition.github.io/2022/downloads/sc2022-detailed-results.zip, linked from https://satcompetition.github.io/2022/downloads.html as "Detailed Results". Size is not stated on the page; the server reports 2,228,514 bytes (HTTP Content-Length, not downloaded). Licence: not stated (none on the download page; the site repository has no licence file); raw files will not be committed. Its file layout must be checked against the 2023 format when it is fetched; the same split rule, U, arms, budgets and evaluation apply, with the 2022 main-track timeout substituted for 5000 s if it differs. The primary decision uses SAT 2023.

## 7. Headroom gate (computed first, before any arm is compared)
On the held-out matrix, compute (a) the max-over-U regret of the best fixed single-utility solver for each u, and (b) the max-over-U regret of the full-data minimax-regret solver. If the full-data minimax-regret solver's worst-case regret is within noise of the best fixed solver's (noise defined in **[OPEN-E]**), the outcome is **INCONCLUSIVE (low headroom)**, not a KILL, and the arm comparison is reported as exploratory.

## 8. Validity checks (failure means INVALID, not KILL)
- Zip SHA-256 equals `97083bfa...a3e2bb6`; 400 x 42 runtime cells, no missing value; stored 10000 handled as censored.
- Replay sampler unit tests: capped sample equals min(runtime, k); finish flag correct; with a very large budget every same-objective arm (B1, B2, B3, M) returns the full-data minimax-regret solver of the sampling distribution, and C1, C2 return the maximiser of their own utility.
- Censoring rule: a sample censored at k point-identifies exactly the utilities in P(k).
- Seeds 0..99; identical instance-draw streams across arms for a given seed (per candidate, [CLOSED-A]).

## 9. Primary metric
Held-out max-over-U regret of the returned candidate, at equal capped CPU-seconds, mean over 100 seeds with its standard error (SE), at each budget of the grid below.
**[CLOSED-F] Budget grid (capped CPU-seconds).** Rule: mu = mean over the 200 x 42 train cells of the capped sample at captime 5000 s, y = min(runtime, 5000) with a stored 10000 counted as 5000 (code: `ic046/budget.py`, `mean_capped_runtime`, applied to the train split from `ic046.data.load_matrices()`). CPU-seconds grid = mu x 42 x {10, 20, 40, 80, 160, 320}; **primary budget B = mu x 3360**. mu is a data description of the train matrix, not a result of the claim: **mu = 2617.4310278813095 s**, giving the grid {1099321.03171015, 2198642.0634203, 4397284.1268406, 8794568.2536812, 17589136.5073624, 35178273.0147248} s and primary B = 8794568.2536812 s. Rationale from scale only: at budget mu x 42 x r, a uniform allocation at 5000 s takes about r runs per candidate in expectation, so the grid spans about 10 to 320 runs per candidate for B1-B3; at the primary budget that is about 80 draws (with replacement) per candidate out of 200 train instances, where sampling noise is still material and allocation can matter, while the largest budget exceeds the cost of the 8400 train cells. The run-count grid {420, 840, 1680, 3360, 6720, 13440} is kept as an exploratory equal-runs report only (section 12), not part of the decision rule.

## 10. Decision rules
All quantities below are evaluated at the primary capped-CPU-seconds budget B (section 9), against the best of B1-B3. Let D = (regret of best same-objective baseline) - (regret of M) at B, relative cut r = D / (regret of best same-objective baseline).
- **GO**: headroom gate passed AND r >= 0.30 AND D >= 3 x the 100-seed SE of the difference.
- **KILL**: headroom gate passed AND (r < 0.10 OR D inside noise, i.e. D < 3 x SE).
- **INCONCLUSIVE**: headroom gate not passed (low headroom), or 0.10 <= r < 0.30 with D >= 3 x SE.
- **[OPEN-E] (proposed close; not yet closed).** The noise definition and the 30% / 10% bars are proposed from the baselines-only (B1-B3), 100-seed pilot under the nmin sampling tie-break, recorded before freeze. A pilot is a noise estimate, not a result of the claim. The SE of D (best baseline - M) cannot be measured without running M; baseline-to-baseline paired spreads are planning proxies only. This proposed close is not a freeze and is not itself a study result.
  - *Sampling tie-break (the rule under this proposed close).* Remaining sampling ties for B3's challenger s and for M's defining competitor j* and challenger s go to the fewest-sampled candidate, then the lowest index (`sample_tiebreak="nmin"` in `ic046/arms.py`). Rank by Rlo_i(c_i) / Ub is unchanged. The returned choice remains i* = argmin_i MRhat_i, lowest index on ties. The [CLOSED-A] radius, bound formula, [0, 1] clip of L and Ub, and the reported epsilon clip are unchanged. B1 and B2 are unchanged. Evidence: `pilot/NOISE_PILOT_nmin.md` and `pilot/noise_pilot_b1b2b3_nmin.json` (json sha256 `1df803c1d8983dbfa69b5aab5023509248613e1eb5fd55c3e8f434a32a545c65`, md sha256 `cbcd9ab5c075197af393a0651b09c0fe48c88f58da5fd899ec481662998e75d5`, `code_commit` `af1562e`). Script: `tools/noise_pilot.py`. The earlier lowest-index sampling rule is kept on record as an unused alternative, not the rule (`pilot/NOISE_PILOT.md`, `pilot/noise_pilot_b1b2b3.json`). Under that unused rule, while the clipped bounds tie, B3's challenger is fixed by the index and B3 samples a subset of the candidates (12, 11 and 9 of 42 on seeds 0, 1 and 2 at B). Under nmin, B3 sampled all 42 candidates on those seeds. B1 and B2 records are identical in the two pilots. The bounds are not left unclipped.
  - *Noise estimates at the primary budget B, from the nmin pilot only.* B1 = B2 held-out max-over-U regret mean 0.0847, SD 0.0425, SE 0.0042 (B1 - B2 = 0 on every seed, the expected behaviour of the specified B2 at this radius, where no candidate is eliminated within the grid). B3: mean 0.0853, SD 0.0464, SE 0.0046. Paired B1 - B3: mean -0.0006, SD 0.0513, SE 0.0051.
  - *Proposed definitions, fixed to the nmin rule.* Within noise (arm comparison): D < 3 x SE_D, SE_D the 100-seed paired SE of (best same-objective baseline - M) at B measured in the main study. Within noise (headroom gate): h < 3 x 0.0051 = 0.0154, with h = (lowest max-over-U regret among the per-u best fixed single-utility solvers) - (max-over-U regret of the full-data minimax-regret solver), using the largest baseline paired SE at B from the nmin pilot (the B1 - B3 paired SE). The 30% / 10% bars are retained, because 3 x 0.0051 / 0.0847 is about 0.18 and does not reach 0.30.

## 11. Theory statement ([CLOSED-G])
The earlier log|U| conjecture is withdrawn and replaced by the following worst-case statement, which follows from the [CLOSED-A] bound; it is not an instance-dependent sample-complexity claim about M, no lower bound is claimed, and the experiment gives empirical evidence only.
1. **Validity of the certificate (any arm using [CLOSED-A] bounds).** With probability at least 1 - delta, simultaneously for all t, the returned i*_t satisfies max_u R_{i*_t}(u) <= epsilon_t = MRup_{i*_t}, where R is regret under the train sampling distribution.
2. **Worst-case size of epsilon.** Let R* = min_i max_u R_i(u) and g(k) = max_{u in U} ubar_u(k) (g(k) = 1 for k < 5000 because of the step utility u_5000 and the truncated log-Laplace members; g(5000) = 0). If every candidate has n runs, all at captime >= k, then on E each mean estimate satisfies |muhat_i(u) - mu_i(u)| <= rad(n) + g(k)/2 and each interval width is at most 2 rad(n) + g(k), hence
   max_u R_{i*}(u) <= R* + 4 rad(n) + 2 g(k)   and   epsilon_t <= R* + 8 rad(n) + 4 g(k).
   Covering the whole U (g = 0) requires captime 5000 s on every run counted, because every truncated log-Laplace member is strictly decreasing up to 5000 s. Then epsilon_t <= R* + epsilon_0 once 8 rad(n) <= epsilon_0, i.e. n >= (32 / epsilon_0^2) ln(2 N m n (n+1) / delta), which holds for n = O(epsilon_0^-2 log(N m / (delta epsilon_0))); the total is N n runs at 5000 s. Relative to one utility (m = 1), the family enters only through the additive ln m inside the logarithm of this union bound.

## 12. Exploratory (not part of the rule)
Context arms C1, C2; an equal-runs report on the run-count grid {420, 840, 1680, 3360, 6720, 13440} (exploratory only, not part of the rule); number of runs per arm at each CPU-seconds budget; per-family breakdown; other tracks in the zip.

## 13. Compute and reproducibility
CPU only, replay from a 150 KB matrix; no solver runs, no GPU. Python 3.13, numpy, scipy, pandas (versions pinned in `requirements-lock.txt` on `cpu-agent`). Code: package `ic046/`, tests in `tests/`.
