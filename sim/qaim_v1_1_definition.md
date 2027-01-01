# Q-AIM v1.1 — definition for the comparison (v0.2, 2026-12-17) — F1–F7 CONFIRMED by the founder (D16); F8 per D15; parameter values TBD placeholders

Baseline of record (D14, founder, 2026-12-17): v1.0 = the preprint's equation set; the deployed `qaim_score_v1.py` is an early implementation of one slice (movement quality and risk indicators), not the definition.

Purpose: a fair middle comparator between v1.0 as published and v2.0, so gains from filling gaps and adding safeguards are separated from gains from new methods (founder's notes). v1.1 keeps v1.0's architecture: adaptive baseline, z-scores, additive weighted fusion, sigmoid score, completeness-based confidence, a rule-based decision policy. **Every item is a documented assumption or safeguard, not a claim about what the published method intends.** The founder, as Q-STATE author, decides which of these are fixes (v1.1) and which are new methods (v2.0).

## What v1.1 contains (each toggleable, so v1.0 → v1.1 can be ablated one step at a time)
| # | Change | Rule | Parameter (TBD unless stated) | Why it is a fix, not a new method |
|---|---|---|---|---|
| F1 | Missing-feature rule | Drop missing features and renormalize weights; report completeness; **withhold the score** when available weight is below a minimum | minimum available weight fraction (proposal: 0.5) | The preprint is silent; counting missing as zero (E0b) reads as normal |
| F2 | Spread floor | `σ_eff = max(σ̂, σ_min)` with `σ_min` a fraction of the initial spread estimate | fraction (proposal: 0.5) | `ε` in the equation exists to stop division by tiny spread; this sets it meaningfully |
| F3 | Robust baseline update | Winsorize the deviation used for updating `μ` and `σ²` at ±c; the raw `z` is still scored and recorded | `c` (proposal: 3) | Limits one extreme session moving the baseline; no new information used |
| F4 | Early update weight | `α_n = max(α, 1/n)` | α (proposal: 0.1, as in the S2 implementation) | Running mean for the first sessions; the fixed-rate form is the limit |
| F5 | Warm-up and immaturity flag | No score until `n_init` readings per feature; flag "baseline immature" until a spread estimate is stable | `n_init` (S2 used 4); stability rule TBD | v1.0 needs an initialization anyway |
| F6 | Timestamps and revision | Record measured / received / assessed times; score as-of the arrival day, allow a labeled revision when late data arrive, keep the original assessment | none | Reproducibility; the original equations do not define timing |
| F7 | Confidence components reported separately | Completeness (v1.0's `C`), quality, recency reported as separate fields; no new overall formula | none | Same quantities as v1.0's `C`, shown unpooled |
| F8 | Documented decision policy | Same Note / Monitor / Escalate mapping as every estimator in the study (tier rule applied to the deviation the estimator has: `z_adapt` for v1.0 and v1.1) | `k`, detector `h`, `m` of `n` (all TBD) | The preprint defers `π`; a stated rule makes the comparison runnable |

## What v1.1 does NOT contain (these are v2.0)
Anchored reference chain and `z_ref`; phase-expected deviation `z_phase`; exposure conditioning (`β`, `Γ`, lag kernels); capacity/load split of Decision-Making; learning-curve-aware baselines and the plateau freeze rule; threshold standard errors in measurement noise; state-space filtering and posterior-based confidence; update gating by illness flag or context; re-anchoring events and the pattern layer; staged unlock by domain maturity (v1.1 uses only the per-feature immaturity flag from F5).

## Comparison design
Estimators: v1.0 (E0a and E0b, as run in S2), v1.1 (this document), v2.0 (tiered dual-baseline with the extensions). All three go through the same tier rules and the same alert definition, on the same simulated crews and seeds. v1.1 is implemented from this text before any evaluation run, tested against hand-computed examples as in S2, and frozen by dated amendment.

## Label-to-tier crosswalk (DRAFT, follows D15: tiers sit on top of the seven labels)
| Preprint label | Tier for evaluation | Counts as an alert (A12, still proposed)? |
|---|---|---|
| Proceed, Progress | none | no |
| Monitor | Note, or Monitor if the 2-of-last-3 / cumulative rule is met | no (Note); no (Monitor) |
| Modify, Recover | Monitor | no |
| Refer | Escalate | yes |
| Retest | Retest (data quality or immaturity; not a severity tier) | no, unless caused by a safety bypass |
| Safety bypass (injury/illness report, impossible reading, extreme vs population) | Escalate or Retest as routed | yes |
The crosswalk is a proposal to be confirmed; thresholds that decide which label an estimator emits remain TBD. Every estimator in the study is mapped through the same crosswalk.

## Open questions for the founder
0. Answered 2026-12-17: tiers sit on top of the seven labels (D15); F1–F7 confirmed as v1.1 fixes (D16).
1. Which of F1–F8 would you have treated as part of v1.0 had you written them down (fixes), and which are new ideas (v2.0)?
2. F1 withhold threshold: withhold below half the available weight, or require named essential features per domain?
3. Is a spread floor (F2) the intended meaning of `ε`, or should `ε` stay a tiny constant?
4. Is Winsorizing the update at ±c acceptable in v1.1, or should extreme values update the baseline unmodified in v1.1?
5. Does F6 (revision allowed with a labeled record) match how AthleteOS should behave?

## Unverified
These choices have not been tested; parameter values are placeholders until set by the founder or calibrated on development seeds only.
