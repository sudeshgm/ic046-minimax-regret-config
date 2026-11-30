# Noise pilot, B3 sampling tie-break 'nmin': baselines only (B1, B2, B3)

**Baselines-only noise estimate, recorded before freeze. Not a result of the claim.** Arms M, C1 and C2 were not run. The section 7 headroom gate and the section 10 decision rules were not computed. This pilot compares a second pre-freeze sampling tie-break for B3; it does not choose the tie-break. `PREREG_DRAFT.md` is not frozen and [OPEN-E] remains open.

## Set-up
- Script: `tools/noise_pilot.py --sample-tiebreak nmin --out pilot/noise_pilot_b1b2b3_nmin.json`. Code at commit `af1562e` (the script and the tie-break option were committed before this run).
- Identical to the as-written pilot (`pilot/NOISE_PILOT.md`, `pilot/noise_pilot_b1b2b3.json`) except for B3's sampling tie-break: remaining ties in the challenger s and in the defining competitor j* go to the fewest-sampled candidate, then the lowest index ('nmin'), instead of the lowest index ('index'). Bounds, radius, clipping, the returned choice (argmin MRhat, lowest index on ties) and B1, B2 are unchanged.
- Seeds 0..99; capped CPU-seconds grid of [CLOSED-F] (mu = 2617.4310278813095 s, primary B = 8794568.2536812 s); metric: held-out max-over-U regret of the returned candidate; one pass per (arm, seed) with checkpoint snapshots (re-checked against independent runs: all equal).
- B1 and B2 records (choice, n_runs, cpu_seconds, held-out regret for every seed and budget) match the as-written pilot exactly (1200 of 1200 records).
- Wall time of the main pass: 40.6 s on 8 CPU workers.

## Held-out max-over-U regret, mean / SD / SE over 100 seeds
| Budget (CPU-s) | B1 mean | B1 SD | B1 SE | B2 mean | B2 SD | B2 SE | B3 mean | B3 SD | B3 SE |
|---|---|---|---|---|---|---|---|---|---|
| 1099321.0 | 0.1367 | 0.0524 | 0.0052 | 0.1367 | 0.0524 | 0.0052 | 0.1176 | 0.0473 | 0.0047 |
| 2198642.1 | 0.1093 | 0.0439 | 0.0044 | 0.1093 | 0.0439 | 0.0044 | 0.1182 | 0.0544 | 0.0054 |
| 4397284.1 | 0.1017 | 0.0484 | 0.0048 | 0.1017 | 0.0484 | 0.0048 | 0.0936 | 0.0444 | 0.0044 |
| 8794568.3 (primary) | 0.0847 | 0.0425 | 0.0042 | 0.0847 | 0.0425 | 0.0042 | 0.0853 | 0.0464 | 0.0046 |
| 17589136.5 | 0.0727 | 0.0393 | 0.0039 | 0.0727 | 0.0393 | 0.0039 | 0.0715 | 0.0362 | 0.0036 |
| 35178273.0 | 0.0616 | 0.0320 | 0.0032 | 0.0616 | 0.0320 | 0.0032 | 0.0615 | 0.0287 | 0.0029 |

Mean runs / mean CPU-seconds per arm: B1: 420 / 1101744, 841 / 2201034, 1680 / 4399684, 3359 / 8796758, 6723 / 17591386, 13441 / 35180559; B2: 420 / 1101744, 841 / 2201034, 1680 / 4399684, 3359 / 8796758, 6723 / 17591386, 13441 / 35180559; B3: 435 / 1101492, 876 / 2200904, 1762 / 4399483, 3562 / 8796933, 7189 / 17591155, 14516 / 35180546.

## Paired differences (same seed), mean / SD / SE over 100 seeds
| Budget (CPU-s) | B1-B2 mean | SD | SE | B1-B3 mean | SD | SE | B2-B3 mean | SD | SE |
|---|---|---|---|---|---|---|---|---|---|
| 1099321.0 | 0.0000 | 0.0000 | 0.0000 | 0.0191 | 0.0701 | 0.0070 | 0.0191 | 0.0701 | 0.0070 |
| 2198642.1 | 0.0000 | 0.0000 | 0.0000 | -0.0088 | 0.0624 | 0.0062 | -0.0088 | 0.0624 | 0.0062 |
| 4397284.1 | 0.0000 | 0.0000 | 0.0000 | 0.0080 | 0.0567 | 0.0057 | 0.0080 | 0.0567 | 0.0057 |
| 8794568.3 (primary) | 0.0000 | 0.0000 | 0.0000 | -0.0006 | 0.0513 | 0.0051 | -0.0006 | 0.0513 | 0.0051 |
| 17589136.5 | 0.0000 | 0.0000 | 0.0000 | 0.0011 | 0.0441 | 0.0044 | 0.0011 | 0.0441 | 0.0044 |
| 35178273.0 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0347 | 0.0035 | 0.0001 | 0.0347 | 0.0035 |

## Implementation check: B3 per-candidate run counts at the primary budget (not a result of the claim)
| Seed | Tie-break | Candidates sampled (of 42) | Fewest runs on a candidate | Top five run counts |
|---|---|---|---|---|
| 0 | nmin | 42 | 49 | 1178, 245, 84, 76, 75 |
| 1 | nmin | 42 | 55 | 1043, 205, 105, 85, 84 |
| 2 | nmin | 42 | 50 | 920, 284, 235, 128, 74 |
| 0 | index | 12 | 0 | 1764, 1726, 19, 10, 1 |
| 1 | index | 11 | 0 | 1770, 1755, 4, 4, 1 |
| 2 | index | 9 | 0 | 1785, 1588, 189, 2, 1 |

Full per-candidate counts (by candidate index) are in the JSON. B2 = B1 is the expected behaviour of the specified B2 at this radius (no candidate is eliminated within the grid).

