# Noise pilot: baselines only (B1, B2, B3)

**Baselines-only noise estimate, recorded before freeze. Not a result of the claim.** Arms M, C1 and C2 were not run. The section 7 headroom gate and the section 10 decision rules were not computed. `PREREG_DRAFT.md` is not frozen.

## Set-up
- Script: `tools/noise_pilot.py`; output: `pilot/noise_pilot_b1b2b3.json` (per-record choice index, run count, CPU-seconds and held-out regret, plus summaries). Code at commit `f8a68c3` plus the pilot script.
- Seeds 0..99; arms B1, B2, B3 as in `PREREG_DRAFT.md` section 5; delta = 0.05; per-candidate instance streams.
- Budget: capped CPU-seconds grid of [CLOSED-F], mu = 2617.4310278813095 s; primary B = 8794568.2536812 s.
- Metric: held-out max-over-U regret of the returned candidate (`ic046.evaluate.max_regret` on the 200 held-out instances).
- One pass per (arm, seed) to the largest budget, with checkpoint snapshots at the smaller budgets. The sampler fires a checkpoint exactly where the arm would stop under that budget (including B2's mid-round stop and its end-of-round elimination), so each snapshot equals an independent run with that budget; this is a unit test (`tests/test_budget.py`) and was re-checked on the real train matrix for B1-B3, seeds 0-1, the four smallest budgets (all equal).
- Wall time of the main pass: 43.7 s on 8 CPU workers.

## Held-out max-over-U regret, mean / SD / SE over 100 seeds
| Budget (CPU-s) | B1 mean | B1 SD | B1 SE | B2 mean | B2 SD | B2 SE | B3 mean | B3 SD | B3 SE |
|---|---|---|---|---|---|---|---|---|---|
| 1099321.0 | 0.1367 | 0.0524 | 0.0052 | 0.1367 | 0.0524 | 0.0052 | 0.1188 | 0.0265 | 0.0027 |
| 2198642.1 | 0.1093 | 0.0439 | 0.0044 | 0.1093 | 0.0439 | 0.0044 | 0.1163 | 0.0236 | 0.0024 |
| 4397284.1 | 0.1017 | 0.0484 | 0.0048 | 0.1017 | 0.0484 | 0.0048 | 0.1125 | 0.0182 | 0.0018 |
| 8794568.3 (primary) | 0.0847 | 0.0425 | 0.0042 | 0.0847 | 0.0425 | 0.0042 | 0.1112 | 0.0124 | 0.0012 |
| 17589136.5 | 0.0727 | 0.0393 | 0.0039 | 0.0727 | 0.0393 | 0.0039 | 0.1109 | 0.0122 | 0.0012 |
| 35178273.0 | 0.0616 | 0.0320 | 0.0032 | 0.0616 | 0.0320 | 0.0032 | 0.1111 | 0.0124 | 0.0012 |

Mean number of runs per arm at each budget: B1: 420, 841, 1680, 3359, 6723, 13441; B2: 420, 841, 1680, 3359, 6723, 13441; B3: 448, 891, 1780, 3562, 7120, 14228. The last run exceeded B by at most 4999.6 s (one run at captime 5000 s).

## Paired differences (same seed), mean / SD / SE over 100 seeds
| Budget (CPU-s) | B1-B2 mean | SD | SE | B1-B3 mean | SD | SE | B2-B3 mean | SD | SE |
|---|---|---|---|---|---|---|---|---|---|
| 1099321.0 | 0.0000 | 0.0000 | 0.0000 | 0.0179 | 0.0571 | 0.0057 | 0.0179 | 0.0571 | 0.0057 |
| 2198642.1 | 0.0000 | 0.0000 | 0.0000 | -0.0069 | 0.0481 | 0.0048 | -0.0069 | 0.0481 | 0.0048 |
| 4397284.1 | 0.0000 | 0.0000 | 0.0000 | -0.0108 | 0.0493 | 0.0049 | -0.0108 | 0.0493 | 0.0049 |
| 8794568.3 (primary) | 0.0000 | 0.0000 | 0.0000 | -0.0265 | 0.0442 | 0.0044 | -0.0265 | 0.0442 | 0.0044 |
| 17589136.5 | 0.0000 | 0.0000 | 0.0000 | -0.0383 | 0.0399 | 0.0040 | -0.0383 | 0.0399 | 0.0040 |
| 35178273.0 | 0.0000 | 0.0000 | 0.0000 | -0.0495 | 0.0330 | 0.0033 | -0.0495 | 0.0330 | 0.0033 |

## Observations about the baselines (implementation behaviour, not the claim)
1. **B2 is identical to B1 at every budget and seed.** With delta = 0.05 and the [CLOSED-A] radius (about 0.34 at 80 runs per candidate), no candidate is ever eliminated within the grid, so successive elimination reduces to round-robin.
2. **B3 degenerates through ties.** Bounds are clipped to [0, 1]; while the radius is large, Rlo_i(u) = 0 for every candidate and Ub = 1 for most cells, so the challenger s = argmin Rlo_i(c_i) is decided by the lowest-index tie-break and stays fixed. On seed 0 at the primary budget B3 sampled 12 of 42 candidates, two of them for almost all runs; unsampled candidates keep the default estimate 1/2. B3's small SD reflects this lock-in, not a stable estimate. M uses the same challenger rule and the same clipped Ub in its choice of j*, so it is exposed to the same tie behaviour.
3. Consequently the B1-B3 paired SE is the only informative pairwise spread here, and it mixes sampling noise with this tie behaviour. If the [CLOSED-A] tie / clipping rule is revised before freeze (for example ranking by unclipped bounds and breaking ties by fewest samples), this pilot must be re-run and the proposal below re-derived.

## Proposed OPEN-E close (noise estimate only)
See `PREREG_DRAFT.md` section 10. The SE of D = (best baseline - M) cannot be measured without running M; the pilot gives only baseline-to-baseline spreads, used here as a planning proxy.

