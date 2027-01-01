# P06 simulation (S0 skeleton, S1 generator, S2 baseline estimators)

All output is SYNTHETIC. See `../simulation_plan.md` and `../model_spec.md`.

## Run
```
~/.venvs/p06-sim/bin/python -I tests/test_generator.py       # 18 tests, S1 gate
~/.venvs/p06-sim/bin/python -I tests/test_estimators.py      # 8 tests, S2 gate
```
`-I` isolates Python from the current folder, so scripts add their own folder to `sys.path`. Environment: Python 3.14.7, numpy 2.5.5 (`env_lock.txt`; venv at `~/.venvs/p06-sim`, outside the drive for speed).

## Files
- `config.py`: phases, features, scenario table s1–s10, seed ranges (dev 1000–1049; evaluation 5000–5199 locked unless `P06_EVAL_UNLOCK=1`).
- `generator.py`: `generate(cfg, seed) -> SimData` with ground truth (state, parts, exposure-explained components, missingness mask, staircase SEs, arrival days). Separate random streams per block, so one seed gives the same crew in every scenario.
- `tests/test_generator.py`: known-in/known-out tests (kernels, decomposition, scenario behavior, reproducibility, seed lock).
- `estimators.py`: E0a/E0b (Q-AIM v1.0, two missing-feature rules), E4 persistence, E5 per-phase mean, and `proxy_alert`.
- `tests/test_estimators.py`: hand-computed checks of the v1.0 equations, missing rules, causality, delayed readings.
- `simulation_prereg.md` and `simulation_prereg_FROZEN_2026-12-16.md` (+ `.sha256`): frozen pre-registration.

## Generator notes
- Structurally different from planned estimators: gamma-shaped adaptation bump, tanh-saturating exposure effects with gamma lag kernels, heavy-tailed noise, informative missingness.
- Feature 0 is a threshold task with its own SE; features 1–2 shift with load but capacity does not (s8); features 0–2 show practice that saturates in about 25 sessions (tau = 8).
- Observed s4 missingness is about 24% overall; confirm that is the intended level.
- Dev-seed s2 late-flight capacity sits about 7 units below s1 because of the hidden decline (sanity check, not a result).

## S2 assumptions (v1.0 as implemented; unconfirmed with the Q-STATE author)
sigma as an EWMA of squared deviations (alpha = 0.1, init from first 4 readings); b = 0; equal weights summing to 1 (weight sweep not yet run); r = +1; q = 1; a reading arriving after its session day counts as missing for that session; baseline not updated when a feature is missing; no clipping of z.
`proxy_alert` (Retest if no estimate or confidence < 0.5; otherwise alert if S < cutoff, swept over 30/40/50) is a **simulation proxy**, not the lab's decision policy.

## Dev-seed sanity check (seeds 1000-1009; not results)
- s2 hidden decline, late flight, decision capacity: mean standardized deviation about -0.4 for E0 vs about -2 for frozen-reference E4/E5 (the adaptive baseline absorbs most of the decline, F1).
- Proxy alert rate in the benign scenario at cutoff 40 is 30-39%, so cutoff 40 is too sensitive for these noise levels; report the sweep and do not tune on it.
- s4 bursts: mean recovery S where at most 1 of 3 features is available is 44.0 (E0a) vs 47.3 (E0b), i.e. E0b is pulled toward neutral (F4).

## Not done
Level A/B/C estimators (S3-S4), the weight sweep, the evaluation run (S5), figures (S6).
**Open before S5 (needs a dated prereg amendment, pre-evaluation):** how to compare estimators on a common scale for RMSE. v1.0 outputs a standardized deviation from an adaptive baseline, not a state in raw units. Proposal: express every estimator's output as a standardized deviation from the frozen preflight reference, define the truth in the same units, and calibrate a single scale factor per estimator on development seeds only.


## Update 2026-12-17 (S3)
Scenarios A4-A8 added to `config.py` and `generator.py` (15 scenarios). New `event` component in the exact decomposition (zero for the original ten); `illness_flag` field. Test `test_original_ten_bit_identical` checks hashes in `tests/golden_original10.json` (made before the change by `tests/make_golden.py`). Scenario classes are in `parameters_fixed.md`. Amendments 5-7 (success bar, 0.25 false-Escalate target, numeric parameters) are recorded in `simulation_prereg.md`; the earlier note that A3 is open is superseded by Amendment 4. Still not built: v1.1 and v2.0 estimators, matched-truth scoring, calibration, evaluation.

## Update 2026-12-17 (S3b: v1.1 and shared tier rule)
`qaim_v11.py` (v1.1, F1-F7 toggleable; F6 revision as `zbar_rev`; F7 fields, where quality and recency are constant 1 in this simulation) and `tiers.py` (shared Note/Monitor/Escalate rule, safety bypass by illness flag, episode counting per person-month). `tests/test_v11.py`: 16 tests with hand-computed values. All 51 tests pass (generator 27, estimators 8, v1.1/tiers 16).
Build-time assumptions to confirm: the tier rule runs on the domain composite index; the 2-of-3 Monitor rule uses the Note level (2.0); CUSUM allowance 0.5; Monitor and Escalate are adverse-only; person tier = max over domains. `H = 4.0` and `ESC_LEVEL = 1.0` are UNCALIBRATED placeholders.
Dev-seed sanity check (seeds 1000-1009, placeholders, not results): Escalates per person-month in s1 about 0.16 for both v1.0 and v1.1; in the decline scenarios (s2, a5, a8) Escalate rates are about equal to benign for both, i.e. the adaptive baseline absorbs the decline (F1), as expected. v1.1 lowers Escalate/Monitor burden in s4 (0.04 vs 0.11).
Not built: v2.0 estimator, matched-truth scoring, calibration, evaluation.

## Update 2026-12-17 (S3c: v2.0 rung A)
`make_priors.py` -> `priors_dev.json` (population spread and phase-offset priors from DEVELOPMENT seeds 1000-1049, scenario s1_benign, frozen). `qaim_v2a.py` (frozen preflight anchor, hierarchical spread, phase offsets with shrinkage, `z_ref`, `z_phase`, `z_adapt`, F1-style composite, maturity cap, illness-flag freeze) and `tiers.tiers_dual_person` (Note/Monitor on either deviation, Escalate on both, cap, flag bypass). `tests/test_v2a.py`: 12 tests with hand-computed values. All 63 tests pass (27 + 8 + 16 + 12).
Assumptions to confirm: NU0 = 4, KAPPA = 10 (person offset prior weight in sessions), N_MATURE = 8 preflight readings per feature (stands in for "stable spread"); the anchor includes preflight practice effects (C3 is rung C); prior offsets are piecewise constant per phase. "Monitor" episodes in the sanity table count rising edges of tier >= 2, so they can be fewer than Escalate episodes.
Dev-seed sanity check (seeds 1000-1009, UNCALIBRATED placeholders H = 4, Escalate level = 1.0; not results). Escalate/Monitor episodes per person-month:
- s1 benign: v1.1 0.16/0.19, rung A 0.15/0.10. s3, a4, a6 (event, no decline): rung A 0.16, 0.11, 0.15 vs v1.1 0.17, 0.15, 0.16.
- Decline scenarios: s2 rung A 0.31 vs v1.1 0.21; a5 0.31 vs 0.18. The frozen anchor keeps seeing the decline that the adaptive baseline absorbs (F1).
- Short preflight (s6, a8): rung A 0.00, because the staged-unlock cap (D12) holds the domain at Note while fewer than 8 preflight readings exist. So in a8 a true decline is never escalated at rung A: the cost of capping that A8 was designed to show. Rung C (posterior-based uncertainty) is the planned replacement.
- Person-specific offsets (kappa 10) versus population-only offsets made little difference in s2 (0.31 vs 0.29).
Not built: rung B, rung C, matched-truth scoring, calibration, evaluation.

## Update 2026-12-17 (S4a: v2.0 rung B)
`qaim_v2b.py`: rung A + exposure conditioning (crew-pooled causal ridge `beta` on lagged, centred, standardized exposures; C5 exponential lag, half-life 2 d; C1 load as an explained, reported term; toggles b, c5, c1, dose). `qaim_v2a.anchors()` factored out; `make_priors.py` now also stores exposure means and SDs (dev seeds only). `tests/test_v2b.py`: 10 tests. All 73 tests pass (27 + 8 + 16 + 12 + 10).
Build-time decision to confirm: cumulative dose is NOT fitted by default (toggle `dose`). Within a phase it is a time trend, so a crew-wide decline would be learned as a dose effect (model_spec section 4 identifiability). It stays in g for reporting.
Assumptions to confirm: HL = 2 days, RIDGE = 50, linear effects, exposures observed without error, pooled beta (no personal effects).
Findings on development seeds (not results):
- Learned signs match the generator in the benign scenario (CO2 and sleep deficit negative, no CO2 effect on domain 1); load is reported as an explained term and, with C1 on, a smaller share of the load spike reads as a state drop than with C1 off.
- Limit: s3 has no CO2 variation before the forced window, so a zero-mean prior cannot explain that first excursion (the learned CO2 effect is still about zero at the event).
- At the uncalibrated placeholders, Escalate episodes per person-month are essentially unchanged from rung A across s1, s3, s5, s8, s9, s2, a5, a7 (differences of 0.01 to 0.02, within seed noise at 10 seeds). Rung B's benefit, if any, is not visible in this crude count; matched-truth scoring and calibration are the real test.
Not built: rung C (state-space, C3, C7, posterior confidence, innovation flag), matched-truth scoring, calibration, evaluation.

## Update 2026-12-17 (S4b: v2.0 rung C)
`qaim_v2c.py` (state-space filter on rung B's residuals, C3, C7, missing-data skip, posterior confidence, drift flag, `tiers_c`), `tiers.tiers_dual_person(monitor_flag=...)`, `tests/test_v2c.py` (13 tests: hand-computed filter steps, clip, C7 gain, C3 correction, drift CUSUM, missing data never moves the estimate and widens the interval, causality, flag freeze). `qaim_v2b` now also exports per-feature residual arrays. Priors extended (`priors_dev.json`: R, Q, P0 by dev-seed predictive likelihood; learning curve from a practice-only dev cohort). All 86 tests pass (27 + 8 + 16 + 12 + 10 + 13).
Dev-seed sanity check (seeds 1000-1009, UNCALIBRATED, not results). Escalate/Monitor episodes per person-month:
- s1 benign: v1.1 0.16/0.19, A 0.15/0.10, B 0.16/0.10, C 0.04/0.12. s2 decline: v1.1 0.21, A 0.31, B 0.33, C 0.16. Rung C is more conservative everywhere at these placeholders (conservative index d = x + 1 sd), so absolute rates are at different operating points and are NOT comparable until calibration to the 0.25 target (Amendment 6).
- Short preflight (s6, a8): rungs A and B give 0.00 (maturity cap); rung C gives 0.05 and 0.24, so the posterior-width replacement of the cap restores detection in a8. With C3 off, a8 drops to 0.15 (C3 matters most there). C7 shows no visible effect in this count.
Not built: matched-truth scoring, calibration, evaluation, figures.

## Update 2026-12-17 (S5a: scoring harness)
`scoring.py` (matched truths per Amendment 4, pooled and within-person correlation, scale factor and scaled RMSE, decline onset, detection delay and misses, episodes per person-month, paired bootstrap summary), `registry.py` (10 estimators incl. ablations, shared tier construction; the rung C drift flag follows the calibrated `h`), `evaluate.py` (scenario x seed x estimator records; evaluation seeds stay locked; dev-seed scale calibration), `tests/test_scoring.py` (12 tests). All 98 tests pass (27 + 8 + 16 + 12 + 10 + 13 + 12). `tiers_c` now takes `h`.
Additions to confirm (clarifications made at build time, before any run): the exposure-adjusted truth `phase_adj = (x - base - adapt - expl)/s` is reported as a DIAGNOSTIC for rungs B and C next to the Amendment 4 truth (which keeps the exposure effect in); `s` is the sample SD of the person's latent AR component; the "recent true level" is the mean of the previous 10 sessions' true state; person-months count sessions from launch on.
Dev-seed demonstration (seeds 1000-1005, SYNTHETIC, uncalibrated thresholds; not results): median pooled correlation with the matched truth. z_ref: v1.0a/v1.1 about 0.57-0.65, rungs A/B 0.71-0.84, rung C 0.73-0.81. z_phase: rungs A/B/C 0.64-0.74. z_adapt (v1.0/v1.1 only): about 0.81-0.82. Against the exposure-adjusted truth in a8, rung C 0.78 vs 0.68-0.69 for A/B.
Not built: threshold calibration (Amendment 6), the evaluation run, figures.

## Update 2026-12-18 (S5b: data-informed robustness family)
`config.py`: new fields (adapt_shape, plateau_tau, co2_scale, body_size, body_gamma, female_frac), `SENSITIVITY_SCENARIOS` (6 scenarios), `ROBUSTNESS_CLASS`, `ANSUR_SUMMARY`, `scenario_class()`. `generator.py`: plateau adaptation shape, CO2 scale, body-size draw on a fifth RNG stream, per-person multiplier on the aftereffect and the load effect, `SimData.body`. `tests/test_sensitivity.py` (9 tests: plateau and recovery time constants, null CO2 isolates the CO2 component, ANSUR moments within sampling error, gamma 0 reproduces the benign crew exactly, gamma scales only the aftereffect, load effect scales with the multiplier, originals draw no body stream). All 107 tests pass (27 + 8 + 16 + 12 + 10 + 13 + 12 + 9); the original ten remain bit-identical by hash (A4-A8 have no stored hash; their unchanged behaviour rests on their own tests and on every new path being off by default).
Pipeline check on development seeds only (not results): estimators run on all six robustness scenarios. Amendment 12 and D28 record the approval. Still not built: threshold calibration (Amendment 6), the evaluation run, figures.

## Update 2026-12-18 (S6: calibration and evaluation)
`calibrate.py` -> `calibrated_params.json`; `run_eval.py scales|eval` -> `scales_dev.json`, `eval_records.json`; `analyze_eval.py` -> `results_eval.md`. Result: Amendment 5 bar NOT MET (criterion 1 fails). See `results_eval.md` and D29.

## Update 2026-12-18 (S7: run ledger)
`runlog.py`, `RUN_LOG.md` (R001-R003 backfilled), `run_eval.py` and `calibrate.py` now require `--amendment N --reason "..."` and write to `runs/<id>/`; `analyze_eval.py [runs/<id>]`. Confirmatory seeds `CONFIRM_SEEDS` 6000-6199 locked behind `P06_CONFIRM_UNLOCK`. `tests/test_runlog.py` (5 tests); 116 tests pass.

## Update 2026-12-19 (S8: crew-size family, built, not yet run)
`config.py`: `CREW_COUNTS`, `CREW_SIZE_SCENARIOS` (96), `CREW_INFO`, `CORPS_TARGET`/`CORPS_SUMMARY`, `NASA_STATURE_RANGE`, `crew_sex_tuple`, new SimConfig fields (`crew_sex`, `stature_range`, `body_means`). `generator.py`: fixed sex, rejection sampling inside the stature range, corps means. `run_eval.py --family crew`. `tests/test_crewsize.py` (10). 122 tests pass; all new settings are off by default so the 15 and the Amendment 12 family are unchanged. No run yet: the confirmatory seeds 6000-6199 are still locked. The secondary per-size recalibration script is not written yet.
