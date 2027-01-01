# P06 simulation — prereg amendments (A4–A8, A10, A11 APPROVED 2026-12-16; A2 APPROVED 2026-12-17; others PROPOSED)

The frozen prereg (`simulation_prereg_FROZEN_2026-12-16.md`, SHA-256 in the `.sha256` file) is unchanged. Status key: **APPROVED** = founder approved 2026-12-16, recorded as Amendment 1 in `simulation_prereg.md`; **PROPOSED** = awaiting a decision; **HOLD/DEFER** = depends on an open item. The generator is not yet changed for approved items; when implemented, the original ten scenarios must stay bit-identical (a test will check) and exact generator parameters for new scenarios are fixed and logged before any evaluation run.

These items follow from decisions D1–D12 in `../decision_log.md` and from the founder's pasted notes. Each needs the founder's go-ahead and a dated amendment before any evaluation seed (5000–5199) is run. None of the generator or estimator code has been changed for them yet.

## Estimators and comparators
- A1. [PROPOSED: same-tier rule now settled by D15 and Amendments 2-3; the estimator itself still to be specified] Add **E7: tiered dual-baseline estimator** (adaptive + anchored + phase-expected; Note/Monitor/Escalate; staged unlock; safety bypass).
- A2. [APPROVED and recorded as Amendment 2, 2026-12-17; v1.1 parameter values still TBD] Add the three-version comparison **v1.0 (as published), v1.1 (clarified/safeguarded), v2.0** so gains from fixing gaps are separated from gains from new methods.
- A3. [REPLACED by Amendment 4, 2026-12-17: index primary with matched truths; latent state secondary and simulation-only] Common scale for RMSE (open item O4): express outputs as standardized deviation from the frozen preflight reference, truth in the same units, one scale factor per estimator calibrated on development seeds only. Needs the founder's decision on the estimand first.

## Scenarios (generator additions)
- A4. [APPROVED] **Legitimate step gain** (training improvement): tests that the rules do not alarm forever or block healthy adaptation.
- A5. [APPROVED] **Decline followed by plateau:** tests that a new plateau is not absorbed or auto-re-anchored (downward re-anchoring needs a person).
- A6. [APPROVED] **Personal-record spike:** tests that a peak does not become the anchor.
- A7. [APPROVED] **Illness/injury flag period:** tests the freeze, the maximum freeze length and the safety bypass.
- A8. [APPROVED] **Immature baseline / short onboarding:** tests staged unlock and the cost of capping (detection delay vs false alarms).
- A9. [DEFER: only if a population prior is simulated] **Mixed-age or heterogeneous crew** (population heterogeneity), if a population prior is simulated.

## Metrics
- A10. [APPROVED] Precision, recall and F1 of alerts; detection delay; **adaptation error** (does the baseline track legitimate change?); alert rates by baseline-maturity level.
- A11. [APPROVED] **False-pattern rate** and pattern-recovery accuracy (true lag and sign recovered vs spurious patterns reported).
- A12. [APPROVED as option 3 and recorded as Amendment 3, 2026-12-17: headline Escalate-only plus burden reporting and a Monitor-burden guardrail] Notes and Monitor are **not alerts** for the false-alert definition; only Escalate and safety-bypass outputs count (the frozen text counts any label other than Proceed/Progress).

## Parameters to set before any run (all TBD)
`k` (Note threshold), `h` (cumulative-detector threshold, calibrated to a target false-alarm rate), `m`/`n` (Escalate persistence), clip size, persistence count for baseline-shift acceptance, maximum freeze length, re-anchor wait length, maturity criteria and the domain fraction that unlocks Monitor.

## Rules
Amendments are dated and listed in the prereg's Amendments section. No amendment made after seeing evaluation results is allowed without a "post hoc" label.

## Still undecided that these items depend on
- Same tier rules applied to every estimator (v1.0 and v1.1 mapped through them using the deviation they have; v2.0 also uses `z_ref` and `z_phase`), because v1.0 has no tiers and a softer alert definition for only the new estimator would win by definition.
- Restated success bar: the approved percentages (25% fewer false alerts, 10% lower RMSE) with a new scenario count (e.g., 10 of 16), and the headline comparison (tiered estimator vs v1.1).
- The target false-alarm rate to which detector thresholds are calibrated (founder's number).
