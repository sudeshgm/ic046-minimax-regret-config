# Data

| Item | Source | Size | Licence | Used for |
|---|---|---|---|---|
| SAT Competition 2023 detailed results (per-instance runtimes) | https://satcompetition.github.io/2023/downloads/sc2023-detailed-results.zip (linked from https://satcompetition.github.io/2023/downloads.html as "Detailed Results (per instance runtimes)") | 169,245 B zip (521,549 B unpacked) | **Not stated** (no licence file in the zip, none on the download page, none on the site repository) | Primary dataset (finite candidate set) |
| Second dataset: SAT Competition 2022 detailed results (not downloaded) | https://satcompetition.github.io/2022/downloads/sc2022-detailed-results.zip (linked from https://satcompetition.github.io/2022/downloads.html as "Detailed Results") | Not stated on the page; 2,228,514 B per HTTP Content-Length | **Not stated** (none on the download page or site repository) | Replication only; layout to be checked against the 2023 format when fetched |

SHA-256 of the zip: `97083bfa320cb980d6943e6d1ae7ae4cd951ea8de5dc38b2598df84a4e3a2bb6`.

## Contents of the zip
| File | Bytes | Contents |
|---|---|---|
| `bench_meta.csv` | 35,150 | 400 instances: hash, author, family, filename |
| `results_main_detailed.csv` | 150,225 | 400 instances x 42 sequential solvers, runtime in seconds, plus `vresult` (sat/unsat/unknown) |
| `results_nolimit_detailed.csv` | 118,080 | No-limits track, 306 instances |
| `results_parallel_detailed.csv` | 59,742 | Parallel track, 15 solvers |
| `results_cloud_detailed.csv` | 23,507 | Cloud track, 3 solvers |
| `results_special_detailed.csv` | 134,845 | Special-innovation track |

Only `results_main_detailed.csv` (with `bench_meta.csv` for instance families) is used for the primary experiment.

**Encoding:** main-track timeout is 5000 s; unsolved runs are stored as 10000 (PAR-2 penalty). Values below 10000 are at most 4999.81 s. Every captime used must be <= 5000 s, and a stored 10000 is treated as "not solved within 5000 s" (right-censored), never as a runtime.

## Handling
- The raw CSV files are **not committed** to this repository while their licence is unstated. `tools/` fetches the zip from the public URL above and checks the SHA-256 before use.
- Only aggregate results, seeds, configuration files and small manifests (for example the instance split as a list of instance hashes) are committed.
