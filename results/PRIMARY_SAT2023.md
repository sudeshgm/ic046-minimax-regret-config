# Primary comparison: sat2023

Label: primary (section 9-10). Code commit `fb135fe`. Seeds 0..99. Arms B1, B2, B3, M with default settings (sampling tie-break nmin, no epsilon target). Metric: held-out max-over-U regret of the returned candidate. Budget unit: capped CPU-seconds; mu = 2617.4310278813095 s; primary B = 8794568.2536812 s.

Headroom gate: h = 0.000000 (low headroom (INCONCLUSIVE; arm comparison exploratory)). Arm comparison status: exploratory (low headroom).

## Decision at the primary budget B (section 10)

| Arm | Mean | SD | SE | Mean runs | Mean CPU-s |
|---|---|---|---|---|---|
| B1 | 0.084666 | 0.042497 | 0.004250 | 3359.4 | 8796757.9 |
| B2 | 0.084666 | 0.042497 | 0.004250 | 3359.4 | 8796757.9 |
| B3 | 0.085278 | 0.046395 | 0.004639 | 3561.7 | 8796932.6 |
| M | 0.091802 | 0.037358 | 0.003736 | 5540.4 | 8796402.7 |

- Best same-objective baseline: B1, B2 (mean 0.084666). Rule: the arm among B1, B2, B3 with the lowest mean held-out max-over-U regret at B; exact ties: all tied arms named, their common mean used (per-seed values of the lowest-index tied arm; tied arms with identical per-seed values give the same D_s).
- D = mean_s (R_best(s) - R_M(s)) = -0.007136; SE_D = 0.005563; 3 x SE_D = 0.016690; D inside noise: True.
- r = D / best-baseline mean = -0.084286 (r < 0.10).
- **Decision: INCONCLUSIVE** (low headroom).

## Section 9 metric over the grid (the decision uses only the primary budget)

| Budget (CPU-s) | B1 mean (SE) | B2 mean (SE) | B3 mean (SE) | M mean (SE) | B1 runs | B2 runs | B3 runs | M runs |
|---|---|---|---|---|---|---|---|---|
| 1099321.0 | 0.1367 (0.0052) | 0.1367 (0.0052) | 0.1176 (0.0047) | 0.1024 (0.0059) | 420 | 420 | 435 | 1741 |
| 2198642.1 | 0.1093 (0.0044) | 0.1093 (0.0044) | 0.1182 (0.0054) | 0.0973 (0.0053) | 841 | 841 | 876 | 2457 |
| 4397284.1 | 0.1017 (0.0048) | 0.1017 (0.0048) | 0.0936 (0.0044) | 0.0943 (0.0044) | 1680 | 1680 | 1762 | 3623 |
| 8794568.3 (B) | 0.0847 (0.0042) | 0.0847 (0.0042) | 0.0853 (0.0046) | 0.0918 (0.0037) | 3359 | 3359 | 3562 | 5540 |
| 17589136.5 | 0.0727 (0.0039) | 0.0727 (0.0039) | 0.0715 (0.0036) | 0.0839 (0.0035) | 6723 | 6723 | 7189 | 9192 |
| 35178273.0 | 0.0616 (0.0032) | 0.0616 (0.0032) | 0.0615 (0.0029) | 0.0627 (0.0029) | 13441 | 13441 | 14516 | 16315 |

Consistency with the recorded baselines-only pilots (records equal for every seed and budget): B1_vs_index_pilot: 600/600; B2_vs_index_pilot: 600/600; B1_vs_nmin_pilot: 600/600; B2_vs_nmin_pilot: 600/600; B3_vs_nmin_pilot: 600/600.
Checkpoint snapshots equal independent runs on the re-checked subset: True.

## Reading under section 7
The headroom gate was not passed (h = 0: on the held-out matrix the full-data minimax-regret solver is also the best fixed solver for two of the utilities, so no fixed single-utility choice is beaten). By section 7 the outcome is **INCONCLUSIVE (low headroom)**, not KILL, and the arm comparison above is exploratory. For transparency, the exploratory comparison at B has M's mean regret above the best same-objective baseline (D < 0, r < 0.10, D inside noise); had the gate been passed, section 10 would have given KILL.
