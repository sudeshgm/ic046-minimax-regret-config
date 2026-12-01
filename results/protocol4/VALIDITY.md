# Protocol 4 section 7 validity checks

Outcome: **PASS**. Code commit `1de1504cae2ab4562a816f0a0f7b501d647e0d1f`.

| Dataset | Usable | Instances | N | Censored cells (fraction) | Max uncensored (s) | Gate half | Seed split (train/held-out) |
|---|---|---|---|---|---|---|---|
| sat2023 | yes | 400 | 42 | 6946 (0.4135) | 4999.81 | 200 | 200/200 |
| sat2024 | yes | 400 | 14 | 1827 (0.3262) | 4982.85 | 200 | 200/200 |
| aslib:CSP-2010 | yes | 2024 | 2 | 792 (0.1957) | 4954.718994 | 1012 | 1012/1012 |
| aslib:GLUHACK-2018 | yes | 353 | 8 | 1551 (0.5492) | 4999.957132 | 176 | 176/177 |
| aslib:SAT03-16_INDU | yes | 2000 | 10 | 4937 (0.2469) | 4999.63 | 1000 | 1000/1000 |
| aslib:SAT11-HAND | yes | 296 | 15 | 2695 (0.6070) | 4995.77 | 148 | 148/148 |
| aslib:SAT11-INDU | yes | 300 | 18 | 1797 (0.3328) | 4999.77 | 150 | 150/150 |
| aslib:SAT11-RAND | yes | 600 | 9 | 2565 (0.4750) | 4953.09 | 300 | 300/300 |
| aslib:SAT16-MAIN | yes | 274 | 25 | 3356 (0.4899) | 4967.889 | 137 | 137/137 |
| aslib:SAT18-EXP | yes | 353 | 37 | 6681 (0.5115) | 4999.995397 | 176 | 176/177 |
| aslib:SAT20-MAIN | yes | 400 | 67 | 13845 (0.5166) | 4999.19 | 200 | 200/200 |

- Stored 10000 censored at every captime: True
- `ic046/` identical to `b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4`: True
- Earlier preregistrations, results, splits and tools unchanged from `8c02285c317cebb0cebc9ea08ed6612afb8b3749`: True
- Test suite: `165 passed in 13.55s`
- SAT 2023 / Protocol 2 / Protocol 3 recorded values reproduced exactly: True / True / True
