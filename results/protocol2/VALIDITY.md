# Protocol 2 section 6 validity checks (SAT Competition 2024 main track)

Outcome: **PASS**. Code commit `e4f4e4b166a2ca47704cf39d7074fb92549a6b4d`.

1. Zip SHA-256 `dfdf1d515fc95e95d3b76f907a2ce67932af1f8905f90c3dd7f743ea6c2b751a` (86068 B); `detailed_main.csv` SHA-256 `a00f623691e3aa4e10adc85ee0d15b63fbaa25a3cef9c5787d81650ea9d821c6` (60069 B): True. Columns hash + 14 solvers + vresult: True. Cells 400 x 14; unique hashes 400; missing 0; stored 10000: 1827; largest value below 10000: 4982.85 s; values in [5000, 10000) or above 10000: 0; stored 10000 censored at every captime and utility 0 under every u: True.
2. Split `split/protocol2_sat2024_split.json` reproduces from the section 3 rule: True; sizes [200, 200]; disjoint: True.
3. `ic046/` identical to `b7f1df668d95a7a3129f9f39d8cfbd9d24f9bef4`: True; test suite: `144 passed in 9.61s`.
4. SAT 2023 validity and headroom values reproduced exactly with the default loader: True.
5. mu = 2194.0767905782145 s (data description); grid = mu x 14 x {10, 20, 40, 80, 160, 320} = 307170.75068095, 614341.5013619, 1228683.0027238, 2457366.0054476, 4914732.0108952, 9829464.0217904 s; primary B = grid[3] = 2457366.0054476 s: True.
