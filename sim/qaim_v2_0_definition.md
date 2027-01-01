# Q-AIM v2.0 (exposure-conditioned) — definition for the comparison (v0.1, 2026-12-17)
Status: headline estimator and Escalate rule APPROVED by the founder (D24, D25; Amendment 9). Everything else is a build-time proposal, logged, to be confirmed. Nothing here has been built or simulated. SYNTHETIC study only; no claim about real athletes or astronauts.

## Structure: a ladder, each rung contains the one below (so the paper reports what each addition buys)
**Headline v2.0 = rung C (full).** Rungs A and B are reported as ablation rungs. If rung C proves infeasible, an amendment is logged before any evaluation run.

| Rung | Contents | Source in model_spec.md |
|---|---|---|
| A | Frozen preflight anchor `μ_ref`; phase offsets `δ[φ]` with shrinkage; hierarchical spread; `z_ref`, `z_phase`, and `z_adapt` reported; shared tier rule | Level A, 3.5 |
| B | A + exposure conditioning `β·g(e)` with lag kernels (C5); capacity vs load split (C1); explained and residual shifts reported | Level B, C1, C5 |
| C | B + local-level state-space filter per domain; missing data skips the update; posterior-based confidence; innovation drift flag; threshold SE as a noise floor (C7); learning-curve baselines (C3) | Level C, C3, C7 |

## Tier inputs and the Escalate rule (D4, D25)
- Three deviations are reported: `z_adapt` (adaptive baseline, the v1.0 quantity), `z_ref` (from the anchor) and `z_phase` (from the phase-expected value, exposure-adjusted from rung B up).
- **Note:** abs(z) > 2 on either `z_ref` or `z_phase`. **Monitor:** the shared rule (2 of last 3, or CUSUM > h) on **either** `z_ref` or `z_phase`. **Escalate:** the shared persistence rule (4 of last 6 beyond the Escalate level) must hold on **both** `z_ref` and `z_phase` (adverse on both), plus the safety bypass. Rationale: far from home and not explained by where this person is expected to be now; avoids escalating the expected adaptation dip.
- All fixed parameters are those of `parameters_fixed.md`; `h` and the Escalate level are calibrated on development seeds to the Amendment 6 target.

## Build-time assumptions (proposals, to confirm)
1. Population priors (spread, phase offsets, process-noise size) are estimated once on development seeds 1000-1049 and frozen; this acts like a prior from earlier missions and is stated as a limitation.
2. Phase offsets are piecewise constant per phase; the generator uses a smooth gamma bump, so the mismatch is deliberate.
3. `β` is pooled across the crew with a zero-mean ridge prior; no per-person random effects in this version.
4. One local-level filter per domain, equal loadings; measurement noise from preflight residuals with `R >= se^2` for the threshold feature (C7).
5. The load effect on readings (C1) is estimated per feature from lagged load; the estimator is not told which features are load-sensitive.
6. Lag kernels (C5) are exponential with half-life prior median 2 days (log-normal, sigma 0.7), deliberately different from the generator's gamma kernels.
7. Learning-curve baseline (C3): saturating practice curve; plateau freeze rule 0.25 SD, last 4 vs prior 4, minimum 10 sessions (approved earlier).
8. Missing data never moves the point estimate toward normal; posterior covariance grows; confidence is a monotone function of posterior spread combined with observability.
9. Innovation drift flag: a persistent standardized innovation bias feeds Monitor ("model no longer fits this person"); it never silently re-baselines.

10. **Cumulative dose is not fitted** in rungs B and C (CONFIRMED by the founder, D26): within a phase it is a time trend, so a crew-wide decline would be learned as a dose effect (model_spec section 4). It stays in the exposure features for reporting; a `dose` toggle exists and is not used in the headline.
11. Rungs A and B built and tested (2026-12-17): `qaim_v2a.py`, `qaim_v2b.py`; assumptions NU0 = 4, KAPPA = 10, N_MATURE = 8, HL = 2 days, RIDGE = 50.

12. **Rung C built (2026-12-17), assumptions CONFIRMED by the founder (D27, Amendment 11):** random-walk latent state per domain (no mean reversion, so missing data never pulls toward normal); innovation clip 3; conservative tier index d = x + CRED * sd_total with CRED = 1 (the posterior width replaces the maturity cap); anchor variance 1/n_pre added to sd_total; drift flag = CUSUM on adverse standardized innovations (allowance 0.5, threshold = the same `h` as the cumulative detector) feeding Monitor only; illness-flag freeze of at most 5 sessions. Filter noise R, process noise Q and initial variance P0 come from the frozen development-seed priors: noise fraction and Q chosen by one-step predictive log-likelihood on dev seeds 1000-1024 (moment estimates of state autocorrelation were unreliable and were not used). The learning-curve prior (C3) is estimated from a development practice-only cohort (no exposure effects, no adaptation), because the benign scenario's lag-kernel warm-up hides the practice curve in early sessions; C3 is applied relative to the 20-session convention of the phase-offset prior. The plateau-freeze rule of C3 belongs to the adaptive baseline and is not implemented in rung C.
13. Known mismatch: the frozen phase-offset prior comes from 20-session preflights that start at day 0 (including the generator's lag-kernel warm-up in early sessions); the short-preflight scenarios (s6, a8) start their sessions at day 48 and do not have that warm-up, so their convention differs slightly. Reported as a limitation, not fixed (the generator is not changed after the original ten were frozen by hash).

## Not in this simulation
Re-anchoring events, the pattern layer, population reference as a context field, and the human-review workflow (their evaluation is A10/A11 in the amendments; their implementation is a later step). Illness-flag gating of baseline updates is implemented as a freeze of at most 5 sessions (parameters_fixed.md).

## Build order
S3c rung A (+tests, hand-computed); S4a rung B; S4b rung C and ablation toggles for C1, C3, C5, C7; then matched-truth scoring, calibration, evaluation.
