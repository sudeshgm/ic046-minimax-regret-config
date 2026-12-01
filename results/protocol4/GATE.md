# Protocol 4 section 3 eligibility gate (train-only gate halves)

Rule: eligible iff share of 2000 instance bootstraps of the gate half with h >= 0.0154 is >= 0.5. Gate half: first floor(n/2) instances by SHA-256(id + "ic046-p4-gate"). Code commit `7b80ddde664b2df08f69bf3128db62d28df77554`.

| Dataset | Gate n | h (gate half) | Bootstrap median | 5% / 95% | P(h >= 0.0154) | P(h = 0) | Eligible |
|---|---|---|---|---|---|---|---|
| sat2023 | 200 | 0.000000 | 0.000000 | 0.000000 / 0.020000 | 0.0810 | 0.6905 | no |
| sat2024 | 200 | 0.000000 | 0.000000 | 0.000000 / 0.000000 | 0.0000 | 1.0000 | no |
| aslib:CSP-2010 | 1012 | 0.000000 | 0.000000 | 0.000000 / 0.000000 | 0.0000 | 1.0000 | no |
| aslib:GLUHACK-2018 | 176 | 0.000000 | 0.000000 | 0.000000 / 0.000000 | 0.0045 | 0.9750 | no |
| aslib:SAT03-16_INDU | 1000 | 0.000000 | 0.000000 | 0.000000 / 0.000000 | 0.0000 | 0.9770 | no |
| aslib:SAT11-HAND | 148 | 0.020270 | 0.000000 | 0.000000 / 0.027027 | 0.1125 | 0.7450 | no |
| aslib:SAT11-INDU | 150 | 0.006667 | 0.000000 | 0.000000 / 0.020000 | 0.0585 | 0.7585 | no |
| aslib:SAT11-RAND | 300 | 0.000000 | 0.000000 | 0.000000 / 0.000000 | 0.0000 | 0.9995 | no |
| aslib:SAT16-MAIN | 137 | 0.000000 | 0.000000 | 0.000000 / 0.011804 | 0.0135 | 0.8075 | no |
| aslib:SAT18-EXP | 176 | 0.000000 | 0.000000 | 0.000000 / 0.015859 | 0.0525 | 0.7670 | no |
| aslib:SAT20-MAIN | 200 | 0.000000 | 0.000000 | 0.000000 / 0.005000 | 0.0075 | 0.9415 | no |

Eligible datasets: none.

**Protocol 4 outcome: INCONCLUSIVE (no eligible dataset).** By section 3 no arm is run and the protocol stops here.
