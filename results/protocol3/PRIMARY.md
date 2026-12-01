# Protocol 3 primary comparison (ASlib SAT11-HAND)

Code commit `fe67deaa2a4e1da735eb6642afa8a46bfc79dc2c`. Seeds 0..99. Arms B1, B2, B3, M with ic046 defaults (sampling tie-break nmin, no epsilon target), N = 15. Metric: held-out max-over-U regret of the returned candidate. Budget: capped CPU-seconds; mu = 3369.316570455406 s; primary B = 4043179.884546487 s. The dataset was chosen after a headroom screen (PROTOCOL3_PREREG.md section 1); this test is not blind to headroom.

Headroom gate (section 7): h = 0.006757 (low headroom (INCONCLUSIVE; arm comparison exploratory)). Arm comparison status: exploratory (low headroom).

## Decision at B (section 9)

| Arm | Mean | SD | SE | Mean runs | Mean CPU-s |
|---|---|---|---|---|---|
| B1 | 0.104797 | 0.037681 | 0.003768 | 1201.9 | 4045484.4 |
| B2 | 0.104797 | 0.037681 | 0.003768 | 1201.9 | 4045484.4 |
| B3 | 0.095676 | 0.038158 | 0.003816 | 1217.2 | 4045627.0 |
| M | 0.120608 | 0.041053 | 0.004105 | 1795.5 | 4045689.0 |

- Best same-objective baseline: B3 (mean 0.095676); exact ties name all tied arms and use the common mean, per-seed values of the lowest-index tied arm.
- D = -0.024932; SE_D = 0.005616; 3 x SE_D = 0.016848; D inside noise: True.
- r = -0.260593 (r < 0.10).
- **Decision: INCONCLUSIVE** (low headroom).
- Counterfactual, not the decision: had the headroom gate passed, section 9 would give KILL (r < 0.10 and D < 3 x SE_D (inside noise)).
- Independent recomputation from the records agrees: True.

## Section 8 metric over the grid (the decision uses only B)

| Budget (CPU-s) | B1 mean (SE) | B2 mean (SE) | B3 mean (SE) | M mean (SE) | B1 runs | B2 runs | B3 runs | M runs |
|---|---|---|---|---|---|---|---|---|
| 505397.5 | 0.1162 (0.0039) | 0.1162 (0.0039) | 0.1147 (0.0035) | 0.1251 (0.0037) | 152 | 152 | 152 | 566 |
| 1010795.0 | 0.1166 (0.0037) | 0.1166 (0.0037) | 0.1119 (0.0036) | 0.1267 (0.0040) | 302 | 302 | 304 | 815 |
| 2021589.9 | 0.1162 (0.0040) | 0.1162 (0.0040) | 0.1048 (0.0038) | 0.1179 (0.0042) | 602 | 602 | 606 | 1174 |
| 4043179.9 (B) | 0.1048 (0.0038) | 0.1048 (0.0038) | 0.0957 (0.0038) | 0.1206 (0.0041) | 1202 | 1202 | 1217 | 1795 |
| 8086359.8 | 0.0946 (0.0039) | 0.0946 (0.0039) | 0.0828 (0.0035) | 0.1089 (0.0045) | 2401 | 2401 | 2442 | 3009 |
| 16172719.5 | 0.0852 (0.0036) | 0.0852 (0.0036) | 0.0695 (0.0023) | 0.0863 (0.0042) | 4802 | 4802 | 4910 | 5451 |

Checkpoint snapshots equal independent runs on the re-checked subset: True.
