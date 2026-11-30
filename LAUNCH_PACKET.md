# IC046 launch packet (one page)
**Idea:** configure algorithms for a whole family U of runtime utilities at once: an anytime, epsilon-certified, COUP-style procedure that shares capped runtime samples across U and samples at the pair defining the worst-case regret.
**Why it could fail:** the objective already exists in abstract bandit form (Shang et al. 2010.08061) and the gain may be only a union bound; with 42 SAT solvers and a stable winner there may be no headroom.
**Pre-registered arms:** same-objective baselines (uniform + plug-in, successive elimination, Shang/Maximin-LUCB adaptation); the method; COUP on midpoint and marginalised utilities as context only.
**Primary metric:** held-out max-over-U regret at equal capped CPU-seconds (primary budget = mean capped train runtime x 3360), 100 seeds, SAT Competition 2023 main track (400 x 42, 200/200 split).
**Headroom gate first:** low headroom = INCONCLUSIVE, not KILL.
**GO:** >= 30% cut vs the best same-objective baseline AND >= 3x the 100-seed SE. **KILL:** cut < 10% or inside noise, with headroom passed. Bars recalibrated from a baselines-only noise pilot before freeze.
**Data:** 169 KB public zip, SHA-256 recorded; licence not stated, so raw files are not committed.
**Compute:** CPU only, minutes; no GPU; no cost.
**Status:** pre-registration frozen as `PREREG.md` on `cpu-agent` (30 Nov 2026; hash in `PREREG.githash`). Open item E is closed from the baselines-only noise pilot. Study (headroom gate, then the section 9–10 comparison) had not been run at freeze.
