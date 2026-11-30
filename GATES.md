# IC046 prior-work and feasibility checks

| Check | Result |
|---|---|
| Prior work | Closest: Shang et al. 2010.08061 (same objective, theory only, uncensored); Maximin-LUCB 1602.04676 (sampling template); Graham et al. 2510.14683 (single utility, post-hoc robustness only). Remaining delta: censored-runtime / captime / anytime-epsilon version for configuration. |
| Data | SAT Competition 2023 detailed results, public, 169 KB, SHA-256 `97083bfa320cb980d6943e6d1ae7ae4cd951ea8de5dc38b2598df84a4e3a2bb6`; 400 instances x 42 main-track solvers, timeout 5000 s, unsolved stored as 10000. Licence not stated; raw files not redistributed. |
| Code | Written from scratch. github.com/drgrhm/practical-coup (code of 2510.14683) returns 404. github.com/drgrhm/coup exists but has no licence file, so no code is copied from it. drgrhm/partial-coup and drgrhm/coup-plus are GPL-3.0 (not used). |
| Compute | CPU only; replay of a 400 x 42 matrix; 6 arms x 100 seeds x a budget grid is expected to take minutes to under an hour on an 8-core CPU. No GPU. |
| Disk | Negligible (< 10 MB including outputs). |
| Further prior work (EJOR) | Schede & Tierney, "A method for the automated configuration of anytime portfolios of algorithms", EJOR 329(2):577-590, 2026 (online 25 Jul 2025), doi:10.1016/j.ejor.2025.07.024, open access (CC BY 4.0 per Crossref). Per-cutoff configuration portfolios for anytime optimisation algorithms; no minimax regret over a utility family, no censored-runtime confidence bounds, no anytime epsilon certificate (per abstract and highlights). Full text not read: the publisher page and the university repository copy (pub.uni-bielefeld.de/record/3007541) refused automated access; to be re-checked against the full text before freeze. |
| Known risk | Under a run-count budget a run at captime < 5000 s carries no more information than a run at 5000 s, so the captime schedule of M cannot reduce runs; its effect is visible only in CPU-seconds (exploratory). Low headroom: with 42 solvers and a clear winner under most utilities, worst-case regret may be near zero for every method. Handled by the pre-registered headroom gate (`PREREG_DRAFT.md` section 7). |

Sources checked 30 Nov 2026: https://api.crossref.org/works/10.1016/j.ejor.2025.07.024; https://ideas.repec.org/a/eee/ejores/v329y2026i2p577-590.html; https://satcompetition.github.io/2022/downloads.html; https://satcompetition.github.io/2023/downloads.html; GitHub API for drgrhm/practical-coup, drgrhm/coup, drgrhm/partial-coup, drgrhm/coup-plus and satcompetition/satcompetition.github.io (licence endpoints).
