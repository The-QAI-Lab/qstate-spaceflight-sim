# Diagnosis of the false-Escalate result (Amendment 16) — EXPLORATORY, development seeds 1000-1049, SYNTHETIC

Run `runs/R006`. Grid of Escalate levels L 0.05-3.0 (extends below the 0.25 floor of Amendment 13); h = 4.0; a7 excluded. Benign scenarios: s10_threshold_noise, s1_benign, s4_sensor_loss, s5_misspecified_effect, s6_short_preflight, s7_practice_only. Decline: a5_decline_plateau, a8_immature_baseline, s2_hidden_decline. 50 seeds per scenario. Nothing here changes a reported result.

## 1. Matched false-alarm budgets (pooled benign false Escalates per person-month): detection and delay at the smallest L that meets each budget

| Budget | Estimator | L | achieved rate | decline detected | median delay (d) |
|---|---|---|---|---|---|
| 0.05 | v1.1 | 1.30 | 0.047 | 14.6% | 87.0 |
| 0.05 | v2A | 1.20 | 0.044 | 59.3% | 42.0 |
| 0.05 | v2B | 1.15 | 0.048 | 59.3% | 42.4 |
| 0.05 | v2C | 0.85 | 0.046 | 85.3% | 57.8 |
| 0.05 | v2C-noC3 | 0.80 | 0.048 | 82.8% | 51.8 |
| 0.05 | v2C-noC7 | 0.85 | 0.048 | 85.3% | 54.0 |
| 0.10 | v1.1 | 1.10 | 0.089 | 39.7% | 81.0 |
| 0.10 | v2A | 0.90 | 0.098 | 65.3% | 35.2 |
| 0.10 | v2B | 0.90 | 0.097 | 64.8% | 34.9 |
| 0.10 | v2C | 0.60 | 0.093 | 96.0% | 41.2 |
| 0.10 | v2C-noC3 | 0.55 | 0.098 | 94.8% | 39.0 |
| 0.10 | v2C-noC7 | 0.60 | 0.094 | 96.2% | 39.0 |
| 0.15 | v1.1 | 0.95 | 0.144 | 65.2% | 59.2 |
| 0.15 | v2A | 0.75 | 0.139 | 66.2% | 32.2 |
| 0.15 | v2B | 0.75 | 0.139 | 66.2% | 30.8 |
| 0.15 | v2C | 0.45 | 0.134 | 98.6% | 36.0 |
| 0.15 | v2C-noC3 | 0.40 | 0.144 | 97.8% | 34.5 |
| 0.15 | v2C-noC7 | 0.45 | 0.136 | 98.7% | 36.0 |
| 0.20 | v1.1 | 0.85 | 0.191 | 79.0% | 52.5 |
| 0.20 | v2A | 0.60 | 0.188 | 66.6% | 23.2 |
| 0.20 | v2B | 0.60 | 0.193 | 66.5% | 23.2 |
| 0.20 | v2C | 0.30 | 0.186 | 99.7% | 30.0 |
| 0.20 | v2C-noC3 | 0.25 | 0.198 | 99.0% | 30.0 |
| 0.20 | v2C-noC7 | 0.30 | 0.188 | 99.7% | 28.5 |
| 0.25 | v1.1 | 0.75 | 0.246 | 90.1% | 39.0 |
| 0.25 | v2A | 0.45 | 0.249 | 66.7% | 14.2 |
| 0.25 | v2B | 0.50 | 0.237 | 66.7% | 17.2 |
| 0.25 | v2C | 0.20 | 0.231 | 100.0% | 24.0 |
| 0.25 | v2C-noC3 | 0.15 | 0.245 | 99.6% | 21.0 |
| 0.25 | v2C-noC7 | 0.20 | 0.234 | 100.0% | 24.0 |

## 2. Behavior at fixed L (index units differ between estimators, so this is shown for orientation only)

| L | v1.1 benign rate | v2C benign rate | v1.1 detection | v2C detection |
|---|---|---|---|---|
| 0.25 | 0.602 | 0.205 | 100.0% | 99.8% |
| 0.5 | 0.423 | 0.118 | 99.6% | 97.8% |
| 0.75 | 0.246 | 0.061 | 90.1% | 90.2% |
| 1.0 | 0.124 | 0.029 | 56.0% | 76.9% |
| 1.5 | 0.021 | 0.007 | 4.9% | 40.8% |
| 2.0 | 0.003 | 0.001 | 0.1% | 15.6% |

## 3. Per-scenario false Escalates at the level that meets the 0.25 budget (v2C vs v1.1)

v1.1: L = 0.75; v2C: L = 0.20 (pooled benign rates 0.246 and 0.231).

| Scenario | class | v1.1 | v2C | v2C / v1.1 |
|---|---|---|---|---|
| s10_threshold_noise | benign | 0.269 | 0.314 | 1.16 |
| s1_benign | benign | 0.288 | 0.331 | 1.15 |
| s4_sensor_loss | benign | 0.121 | 0.183 | 1.51 |
| s5_misspecified_effect | benign | 0.286 | 0.142 | 0.50 |
| s6_short_preflight | benign | 0.265 | 0.271 | 1.02 |
| s7_practice_only | benign | 0.245 | 0.143 | 0.58 |
| a4_step_gain | event_no_decline | 0.272 | 0.255 | 0.94 |
| a6_pr_spike | event_no_decline | 0.288 | 0.329 | 1.14 |
| s3_transient_excursion | event_no_decline | 0.292 | 0.341 | 1.17 |
| s8_load_spike | event_no_decline | 0.287 | 0.333 | 1.16 |
| s9_delayed_exposure | event_no_decline | 0.295 | 0.363 | 1.23 |

Scenarios where v2C is at least 25% lower than v1.1: 2 of 11 (development seeds, descriptive; criterion 1 needs at least 60% of the no-decline scenarios).

Spread across benign scenarios (max/min of per-scenario rate): v1.1 2.4x, v2C 2.3x

## 4. Persistence of false Escalate episodes at the 0.25 budget (benign scenarios)

| Estimator | L | episodes | sessions in Escalate per episode |
|---|---|---|---|
| v1.1 | 0.75 | 5969 | 3.93 |
| v2A | 0.45 | 5378 | 4.60 |
| v2B | 0.50 | 5121 | 4.26 |
| v2C | 0.20 | 4979 | 4.85 |
| v2C-noC3 | 0.15 | 5298 | 4.88 |
| v2C-noC7 | 0.20 | 5058 | 4.85 |

## 5. Reading

1. **Calibration equalizes the budget by construction, so criterion 1 can only be met through scenario heterogeneity.** Both estimators are set to the same pooled benign false-Escalate rate (about 0.23-0.25), so a 25% reduction in most scenarios would require v2C to be systematically quieter in each one, not just on average. It is quieter in two scenarios (s5 misspecified effect 0.50x, s7 practice only 0.58x) and louder in the others, including every event scenario (1.14x to 1.23x). The spread of per-scenario rates is the same for both (2.4x and 2.3x). This is consistent with the evaluation result and explains why the bar was missed: the bar tests false alarms at a matched budget, and the gain of v2C is not there.
2. **At fixed L, v2C raises far fewer false alarms (0.029 vs 0.124 at L = 1.0), but its index is smaller in magnitude** (the filter shrinks deviations), so equal budgets need a much lower L (0.20 vs 0.75). The benefit shows up as detection at a given false-alarm budget, not as a lower false-alarm rate at a given budget.
3. **Detection at matched budgets favors v2C at every budget examined** (development seeds): 85% vs 15% at a budget of 0.05, 96% vs 40% at 0.10, 99% vs 65% at 0.15, 99.7% vs 79% at 0.20, 100% vs 90% at 0.25, with shorter median delay at each (for example 24 vs 39 days at 0.25). Rungs A and B plateau at about 66% because of the maturity cap. This is the more informative comparison, and it was not the pre-registered criterion.
4. **False episodes are fewer but longer for v2C** (about 4.9 vs 3.9 sessions per episode), as expected from a smoothed state.
5. **Caveats.** Development seeds only; the v2.0 priors were fitted on these same seeds, so the v2C advantage here is likely optimistic and must not be reported as a result. The calibrated v2C level here (0.20) is below the 0.25 floor used in the evaluation, which is why the evaluation sat at the floor with a rate of 0.205. Exploratory and descriptive; the pre-registered bar remains not met.
6. **What this suggests for the paper (not a change to any result):** report the false-alarm finding as is, add the matched-budget detection comparison as an exploratory result with its caveat, and, if the group wants a confirmatory version, state it in a new amendment as a detection-at-matched-budget criterion on fresh seeds (6000-6199 are already used once; a further confirmatory block would need to be defined) with priors not fitted on the evaluation data.


## 6. Follow-up analysis of the saved curves (2026-12-19; no new run; exploratory, development seeds)
Computed from `diagnosis_curves.json` with detection interpolated at each pooled benign false-alarm budget.
1. **Per decline scenario, detection at a matched budget (v1.1 / v2C).** Budget 0.05: a5 9% / 73%, a8 21% / 94%, s2 19% / 93%. Budget 0.10: a5 31% / 93%, a8 53% / 98%, s2 50% / 99%. Budget 0.15: 54% / 97%, 74% / 100%, 74% / 100%. Budget 0.25: 83% / 100%, 95% / 100%, 94% / 100%. The v2C advantage appears in every decline scenario and is largest at tight budgets and in a5.
2. **Mean detection over budgets 0.01 to 0.25:** v1.1 0.53, v2A 0.63, v2B 0.63, v2C 0.93, v2C-noC3 0.91, v2C-noC7 0.93. The learning-curve correction (C3) adds about 2 points; removing the threshold noise floor (C7) changes nothing on this measure, so no detection benefit of C7 is shown here.
3. **Cost in event scenarios.** At the same pooled benign budget, mean false Escalates in the five no-decline event scenarios (s3, s8, s9, a4, a6) are higher for v2C: 0.143 against 0.132 at budget 0.10 and 0.324 against 0.287 at 0.25. v2C does not explain exposure-driven events away well enough to be quieter there. A possible reason is that its simplified exposure model (exponential lag, linear effect) is misspecified relative to the generator; this was not tested.
4. **Operating-point caution.** To meet the same budget, v2C needs a lower Escalate level than v1.1; the ratio of levels (v2C / v1.1) is 0.65 at budget 0.05, 0.55 at 0.10, 0.47 at 0.15, 0.35 at 0.20 and 0.27 at 0.25. At 0.25 the v2C level is about 0.2 index units, so the Escalate rule is close to a persistent-sign test and near-100% detection there is partly easy. The tight budgets (0.05 to 0.10) are the more informative comparison.
5. **Limits.** 50 development seeds; priors fitted on these seeds (likely optimistic for v2.0); three decline scenarios; one generator family. Nothing here changes a reported result or the Amendment 5 bar.
6. **Suggestion for a confirmatory check (needs a new amendment and unused seeds):** make detection at a budget of 0.05 to 0.10 the primary criterion, fit priors on data separate from the evaluation, and report the event-scenario false-alarm cost as a pre-stated secondary outcome.
