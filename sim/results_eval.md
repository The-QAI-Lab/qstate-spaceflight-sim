# Evaluation results (seeds 5000-5199) — SYNTHETIC simulation, not evidence about real people

Headline v2C vs comparator v1.1 (both at calibrated Escalate levels, h = 4.0); criteria are those of Amendment 5. Paired intervals are 95% bootstrap over seeds.


## Criterion 1 — Escalate false alerts per person-month, v2C vs calibrated v1.1

| Scenario | Class | v2C | comparator | reduction | paired diff (v2C - comp) [95% CI] |
|---|---|---|---|---|---|
| s1_benign | benign | 0.301 | 0.283 | -7% no | 0.019 [0.009, 0.028] |
| s4_sensor_loss | benign | 0.174 | 0.127 | -37% no | 0.047 [0.040, 0.055] |
| s5_misspecified_effect | benign | 0.119 | 0.279 | 57% PASS | -0.160 [-0.168, -0.152] |
| s6_short_preflight | benign | 0.259 | 0.265 | 2% no | -0.006 [-0.016, 0.004] |
| s7_practice_only | benign | 0.120 | 0.234 | 49% PASS | -0.114 [-0.122, -0.107] |
| s10_threshold_noise | benign | 0.289 | 0.276 | -5% no | 0.013 [0.003, 0.022] |
| s3_transient_excursion | event_no_decline | 0.305 | 0.287 | -6% no | 0.017 [0.007, 0.028] |
| s8_load_spike | event_no_decline | 0.302 | 0.284 | -6% no | 0.018 [0.008, 0.028] |
| s9_delayed_exposure | event_no_decline | 0.328 | 0.290 | -13% no | 0.038 [0.028, 0.048] |
| a4_step_gain | event_no_decline | 0.229 | 0.264 | 13% no | -0.035 [-0.043, -0.026] |
| a6_pr_spike | event_no_decline | 0.300 | 0.283 | -6% no | 0.017 [0.008, 0.026] |

Scenarios with at least 25% lower: **2 of 11** (18%; need >= 60%) -> **NOT MET**

## Criterion 1 — Escalate false alerts per person-month, v2C vs v1.1 at uncalibrated placeholders (h 4.0, L 1.0)

| Scenario | Class | v2C | comparator | reduction | paired diff (v2C - comp) [95% CI] |
|---|---|---|---|---|---|
| s1_benign | benign | 0.301 | 0.169 | -78% no | 0.132 [0.123, 0.141] |
| s4_sensor_loss | benign | 0.174 | 0.058 | -201% no | 0.116 [0.109, 0.124] |
| s5_misspecified_effect | benign | 0.119 | 0.135 | 12% no | -0.015 [-0.022, -0.009] |
| s6_short_preflight | benign | 0.259 | 0.155 | -67% no | 0.104 [0.095, 0.114] |
| s7_practice_only | benign | 0.120 | 0.080 | -51% no | 0.041 [0.035, 0.047] |
| s10_threshold_noise | benign | 0.289 | 0.158 | -82% no | 0.130 [0.121, 0.139] |
| s3_transient_excursion | event_no_decline | 0.305 | 0.169 | -81% no | 0.136 [0.127, 0.145] |
| s8_load_spike | event_no_decline | 0.302 | 0.168 | -80% no | 0.134 [0.125, 0.143] |
| s9_delayed_exposure | event_no_decline | 0.328 | 0.173 | -90% no | 0.155 [0.145, 0.165] |
| a4_step_gain | event_no_decline | 0.229 | 0.162 | -41% no | 0.067 [0.059, 0.074] |
| a6_pr_spike | event_no_decline | 0.300 | 0.169 | -78% no | 0.131 [0.123, 0.140] |

Scenarios with at least 25% lower: **0 of 11** (0%; need >= 60%) -> **NOT MET**

## Criterion 2 — detection non-inferiority (decline scenarios, Escalate)

| Scenario | v2C detected | v1.1 detected | rate diff (pts) | v2C median delay (d) | v1.1 median delay (d) | delay diff (d) |
|---|---|---|---|---|---|---|
| s2_hidden_decline | 1597/1600 (99.8%) | 1464/1600 (91.5%) | +8.3 | 27.0 | 42.0 | -15.0 |
| a5_decline_plateau | 1582/1600 (98.9%) | 1298/1600 (81.1%) | +17.8 | 27.0 | 44.2 | -17.2 |
| a8_immature_baseline | 1596/1600 (99.8%) | 1510/1600 (94.4%) | +5.4 | 18.0 | 51.0 | -33.0 |

Pooled over decline scenarios: v2C 99.5% vs v1.1 89.0% (difference +10.5 points; must be >= -5); median delay 25.5 vs 45.8 days (difference -20.2; must be <= +7) -> **MET**

## Criterion 3 — matched-truth correlation (primary: baseline-relative index, `corr_ref`), v2C vs v1.1

| Scenario | v2C | v1.1 | paired diff [95% CI] | higher |
|---|---|---|---|---|
| s1_benign | 0.813 | 0.644 | +0.169 [+0.162, +0.174] | yes |
| s2_hidden_decline | 0.778 | 0.607 | +0.172 [+0.166, +0.177] | yes |
| s3_transient_excursion | 0.815 | 0.643 | +0.172 [+0.166, +0.178] | yes |
| s4_sensor_loss | 0.762 | 0.710 | +0.052 [+0.046, +0.058] | yes |
| s5_misspecified_effect | 0.795 | 0.694 | +0.101 [+0.095, +0.106] | yes |
| s6_short_preflight | 0.725 | 0.648 | +0.076 [+0.068, +0.084] | yes |
| s7_practice_only | 0.652 | 0.721 | -0.069 [-0.074, -0.064] | no |
| s8_load_spike | 0.812 | 0.644 | +0.169 [+0.162, +0.174] | yes |
| s9_delayed_exposure | 0.817 | 0.632 | +0.185 [+0.179, +0.191] | yes |
| s10_threshold_noise | 0.803 | 0.624 | +0.178 [+0.172, +0.184] | yes |
| a4_step_gain | 0.884 | 0.595 | +0.289 [+0.285, +0.293] | yes |
| a5_decline_plateau | 0.742 | 0.616 | +0.126 [+0.119, +0.133] | yes |
| a6_pr_spike | 0.816 | 0.659 | +0.156 [+0.150, +0.162] | yes |
| a7_illness_flag | 0.816 | 0.638 | +0.178 [+0.172, +0.184] | yes |
| a8_immature_baseline | 0.684 | 0.573 | +0.111 [+0.101, +0.121] | yes |

Scenarios where v2C is higher: **14 of 15** (93%; need >= 60%) -> **MET**

## Criterion 4 — Monitor burden (episodes per person-month), v2C vs v1.1

| Scenario | v2C | v1.1 | paired diff [95% CI] |
|---|---|---|---|
| s1_benign | 0.172 | 0.273 | -0.101 [-0.109, -0.093] |
| s2_hidden_decline | 0.132 | 0.369 | -0.237 [-0.244, -0.230] |
| s3_transient_excursion | 0.168 | 0.279 | -0.111 [-0.119, -0.102] |
| s4_sensor_loss | 0.263 | 0.162 | +0.101 [+0.092, +0.110] |
| s5_misspecified_effect | 0.311 | 0.298 | +0.013 [+0.003, +0.022] |
| s6_short_preflight | 0.219 | 0.262 | -0.042 [-0.052, -0.033] |
| s7_practice_only | 0.353 | 0.261 | +0.092 [+0.082, +0.102] |
| s8_load_spike | 0.172 | 0.275 | -0.103 [-0.111, -0.095] |
| s9_delayed_exposure | 0.164 | 0.281 | -0.117 [-0.125, -0.110] |
| s10_threshold_noise | 0.175 | 0.266 | -0.091 [-0.099, -0.082] |
| a4_step_gain | 0.173 | 0.254 | -0.081 [-0.088, -0.074] |
| a5_decline_plateau | 0.144 | 0.325 | -0.182 [-0.189, -0.175] |
| a6_pr_spike | 0.173 | 0.273 | -0.100 [-0.108, -0.092] |
| a7_illness_flag | 0.165 | 0.284 | -0.119 [-0.128, -0.110] |
| a8_immature_baseline | 0.153 | 0.352 | -0.199 [-0.208, -0.191] |

Mean over the 15 scenarios: v2C 0.196 vs v1.1 0.281 -> **MET** (also see per-scenario rows)

## Secondary — standardized RMSE vs the matched truth (reported, not a gate)

| Scenario | v2C ref | v1.1 ref | change |
|---|---|---|---|
| s1_benign | 0.951 | 1.573 | -40% |
| s2_hidden_decline | 1.071 | 2.030 | -47% |
| s3_transient_excursion | 0.941 | 1.560 | -40% |
| s4_sensor_loss | 1.051 | 1.166 | -10% |
| s5_misspecified_effect | 0.845 | 0.929 | -9% |
| s6_short_preflight | 1.228 | 1.714 | -28% |
| s7_practice_only | 0.954 | 0.726 | +31% |
| s8_load_spike | 0.952 | 1.574 | -40% |
| s9_delayed_exposure | 0.935 | 1.590 | -41% |
| s10_threshold_noise | 0.967 | 1.587 | -39% |
| a4_step_gain | 0.928 | 1.568 | -41% |
| a5_decline_plateau | 1.038 | 1.896 | -45% |
| a6_pr_spike | 0.961 | 1.564 | -39% |
| a7_illness_flag | 0.959 | 1.685 | -43% |
| a8_immature_baseline | 1.454 | 2.586 | -44% |

## Ladder at the calibrated operating points (mean over scenarios in each class)

| Estimator | benign Esc rate | event Esc rate | decline detected (Esc) | corr_ref (15 scen) | Monitor rate |
|---|---|---|---|---|---|
| v1.0a | 0.228 | 0.253 | 83.6% | 0.638 | 0.263 |
| v1.0b | 0.240 | 0.281 | 88.4% | 0.637 | 0.277 |
| v1.1 | 0.244 | 0.281 | 89.0% | 0.643 | 0.281 |
| E4 | 0.249 | 0.343 | 97.2% | 0.767 | 0.125 |
| E5 | 0.192 | 0.151 | 100.0% | 0.554 | 0.126 |
| v2A | 0.252 | 0.466 | 66.6% | 0.813 | 0.143 |
| v2B | 0.240 | 0.439 | 66.6% | 0.813 | 0.144 |
| v2C | 0.210 | 0.293 | 99.5% | 0.781 | 0.196 |
| v2C-noC3 | 0.202 | 0.293 | 98.7% | 0.777 | 0.197 |
| v2C-noC7 | 0.213 | 0.296 | 99.5% | 0.781 | 0.196 |

## Robustness family (not part of the bar; Amendment 12): v2C vs v1.1

| Scenario | Esc rate v2C | Esc rate v1.1 | corr_ref v2C | corr_ref v1.1 |
|---|---|---|---|---|
| d1_plateau_adaptation | 0.365 | 0.348 | 0.811 | 0.617 |
| d3_null_co2 | 0.288 | 0.284 | 0.820 | 0.643 |
| d4_fast_recovery | 0.283 | 0.274 | 0.816 | 0.645 |
| d5_body_g0 | 0.301 | 0.283 | 0.813 | 0.644 |
| d5_body_g05 | 0.303 | 0.283 | 0.814 | 0.645 |
| d5_body_g10 | 0.308 | 0.286 | 0.816 | 0.646 |
