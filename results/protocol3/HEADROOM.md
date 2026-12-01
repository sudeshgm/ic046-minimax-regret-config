# Protocol 3 section 7 headroom gate (ASlib SAT11-HAND)

Computed on the held-out matrix before any arm comparison.

| Utility | Best fixed solver (index) | Its max-over-U regret |
|---|---|---|
| step_100 | 8 | 0.067568 |
| step_300 | 8 | 0.067568 |
| step_1000 | 8 | 0.067568 |
| step_3000 | 9 | 0.081081 |
| step_5000 | 9 | 0.081081 |
| tll_30 | 8 | 0.067568 |
| tll_100 | 8 | 0.067568 |
| tll_300 | 8 | 0.067568 |
| tll_1000 | 8 | 0.067568 |
| tll_3000 | 9 | 0.081081 |

- Lowest max-over-U regret among the per-u best fixed solvers: 0.067568
- Full-data minimax-regret solver (index 1): max-over-U regret 0.060811
- h = 0.006757; threshold 0.0154; within noise: True
- Headroom gate: **low headroom (INCONCLUSIVE; arm comparison exploratory)**
