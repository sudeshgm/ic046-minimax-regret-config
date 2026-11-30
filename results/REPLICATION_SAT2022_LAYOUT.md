# SAT Competition 2022 replication ([CLOSED-D]): layout check, replication not run

Label: replication. Nothing here changes the SAT 2023 decision.

- Fetched https://satcompetition.github.io/2022/downloads/sc2022-detailed-results.zip to the gitignored `data/sc2022/` (not committed). Size 2228514 B (equal to the recorded HTTP Content-Length); SHA-256 `d0d3b198b1f8e5c45c4c038ff2c14ac32b239f15fe48cbbd3873ee34f917a2b8` (no published checksum to compare against).
- Members: anni-clo-sat.csv, anni-clo-unsat.csv, anni-clo.csv, anni-par-sat.csv, anni-par-unsat.csv, anni-par.csv, anni-seq-sat.csv, anni-seq-unsat.csv, anni-seq.csv, main-clo-sat.csv, main-clo-unsat.csv, main-clo.csv, main-par-sat.csv, main-par-unsat.csv, main-par.csv, main-seq-sat.csv, main-seq-unsat.csv, main-seq.csv, nolimits.csv.

| Item | SAT 2023 | SAT 2022 (`main-seq.csv`) | Match |
|---|---|---|---|
| Main-track file | `results_main_detailed.csv` | `main-seq.csv` | no |
| Instance metadata | `bench_meta.csv` | none (a `benchmark` column with file names) | no |
| Non-solver columns | hash, vresult | hash, benchmark, verified-result, claimed-result | no |
| Instances | 400 | 400 (400 unique 32-character hashes) | yes |
| Solver columns | 42 | 50 (7 names in common with 2023) | no |
| Timeout / unsolved code | 5000 s / 10000 | largest value below 10000: 4998.57 s; stored 10000: 6572; values in [5000, 10000): 0 | yes |
| Missing cells | 0 | 0 | yes |

**Stopped.** The layout does not match the 2023 format: the main-track file is main-seq.csv (not results_main_detailed.csv), there is no bench_meta.csv (instance names are in a 'benchmark' column), the non-solver columns are hash, benchmark, verified-result, claimed-result (2023: hash, vresult), and there are 50 solver columns instead of 42. The pre-registered budget grid is written as mu x 42 x {10, ..., 320} with N = 42 candidates, so applying it to 50 candidates needs a rule that PREREG.md does not state. The replication was not run.
