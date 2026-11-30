# Protocol 2 primary comparison (SAT Competition 2024 main track)

Code commit `3063685a1eb39e88f040409b835634922ca3c8c2`. Seeds 0..99. Arms B1, B2, B3, M with ic046 defaults (sampling tie-break nmin, no epsilon target), N = 14. Metric: held-out max-over-U regret of the returned candidate. Budget: capped CPU-seconds; mu = 2194.0767905782145 s; primary B = 2457366.0054476 s.

Headroom gate (section 7): h = 0.000000 (low headroom (INCONCLUSIVE; arm comparison exploratory)). Arm comparison status: exploratory (low headroom).

## Decision at B (section 9)

| Arm | Mean | SD | SE | Mean runs | Mean CPU-s |
|---|---|---|---|---|---|
| B1 | 0.047050 | 0.073168 | 0.007317 | 1120.5 | 2459559.4 |
| B2 | 0.047050 | 0.073168 | 0.007317 | 1120.5 | 2459559.4 |
| B3 | 0.043750 | 0.073231 | 0.007323 | 1203.6 | 2459461.3 |
| M | 0.025850 | 0.060420 | 0.006042 | 1830.0 | 2459123.5 |

- Best same-objective baseline: B3 (mean 0.043750); exact ties name all tied arms and use the common mean, per-seed values of the lowest-index tied arm.
- D = 0.017900; SE_D = 0.007986; 3 x SE_D = 0.023958; D inside noise: True.
- r = 0.409143 (r >= 0.30).
- **Decision: INCONCLUSIVE** (low headroom).
- Counterfactual, not the decision: had the headroom gate passed, section 9 would give KILL (D < 3 x SE_D (inside noise)).
- Independent recomputation from the records agrees: True.

## Section 8 metric over the grid (the decision uses only B)

| Budget (CPU-s) | B1 mean (SE) | B2 mean (SE) | B3 mean (SE) | M mean (SE) | B1 runs | B2 runs | B3 runs | M runs |
|---|---|---|---|---|---|---|---|---|
| 307170.8 | 0.1132 (0.0089) | 0.1132 (0.0089) | 0.1242 (0.0080) | 0.0933 (0.0085) | 140 | 140 | 144 | 486 |
| 614341.5 | 0.1031 (0.0085) | 0.1031 (0.0085) | 0.0989 (0.0083) | 0.0607 (0.0078) | 279 | 279 | 291 | 742 |
| 1228683.0 | 0.0880 (0.0085) | 0.0880 (0.0085) | 0.0714 (0.0083) | 0.0397 (0.0070) | 559 | 559 | 591 | 1144 |
| 2457366.0 (B) | 0.0471 (0.0073) | 0.0471 (0.0073) | 0.0438 (0.0073) | 0.0258 (0.0060) | 1121 | 1121 | 1204 | 1830 |
| 4914732.0 | 0.0185 (0.0053) | 0.0185 (0.0053) | 0.0221 (0.0056) | 0.0148 (0.0048) | 2241 | 2241 | 2449 | 3096 |
| 9829464.0 | 0.0000 (0.0000) | 0.0000 (0.0000) | 0.0000 (0.0000) | 0.0045 (0.0026) | 4483 | 4483 | 5040 | 5555 |

Checkpoint snapshots equal independent runs on the re-checked subset: True.
