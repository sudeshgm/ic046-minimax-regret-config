# IC046: Minimax-regret algorithm configuration over a utility family

**Status: preparation.** `main` holds the launch-preparation documents only. The pre-registration is a draft (`PREREG_DRAFT.md`); it becomes `PREREG.md` on branch `cpu-agent` and is committed (with its git hash recorded) before any real result is computed. Experimental code and results live on `cpu-agent`.

## Question
Utilitarian algorithm configuration (COUP and its relatives) picks the configuration with the highest expected utility of runtime, for one fixed utility function. In practice the utility (for example the captime, or the scale of a log-Laplace utility) is uncertain. Can an anytime, epsilon-certified, COUP-style procedure that shares capped runtime samples across a whole family U of utilities return a configuration whose **worst-case regret over U** is lower, at equal capped CPU-seconds, than simple procedures that target the same objective?

## Method in one paragraph
Keep confidence bounds on the expected utility of every candidate under every u in U, computed from the same capped runtime samples (a sample capped at captime k gives exact information for every utility that only depends on runtimes up to k). Maintain an empirical minimax-regret candidate and its strongest challenger (the pair that defines the worst-case regret), and direct LUCB-style sampling and captime increases at that pair. Stop, or report at any time, with an epsilon certificate on the max-over-U regret of the returned candidate.

## Files
- `PREREG_DRAFT.md`: **DRAFT** pre-registration (method, arms, data split, gates, decision rules, open items). Not frozen.
- `GATES.md`: prior-work position and feasibility checks, with sources.
- `PREP_STEPS.md`: ordered run plan and environment pins.
- `DATA.md`: data needed, size, checksum, licence status.
- `LAUNCH_PACKET.md`: one-page summary.
- `ic046/`: replay sampler, utility family, confidence bounds, arms B1, B2, B3, C1, C2, M and the held-out evaluator, implemented from `PREREG_DRAFT.md`.
- `tests/`: validity checks of `PREREG_DRAFT.md` section 8 (`python3 -m pytest tests/`).

## Closest prior work
Shang, Shao & Qian (arXiv:2010.08061); Garivier, Kaufmann & Koolen, Maximin-LUCB (arXiv:1602.04676); Graham et al., Practical, Utilitarian Algorithm Configuration (arXiv:2510.14683); COUP and related (arXiv:2405.18246, 2310.20401, 2205.13028). See `PREREG_DRAFT.md` section 3.
