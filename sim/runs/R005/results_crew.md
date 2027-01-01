# Crew-size family results (confirmatory seeds 6000-6199) — SYNTHETIC; descriptive, no pass/fail bar

Run folder `runs/R005`. 12 fixed mixed-sex crews (three each of 4, 5, 6, 7; at gamma 0 the three of a size are identical replicates, so tables use one per size), estimators and priors unchanged. 'frozen' = Amendment 13 Escalate levels (set at n = 8; the primary analysis, a test of transfer); 'bysize' = levels recalibrated per crew size on development seeds (secondary). Pairs are matched by scenario and seed; compositions are fixed, so between-composition spread is shown but not generalized.


## PRIMARY: frozen calibration

### A. False Escalates per person-month, benign scenarios (s1, s6), by crew size (target at calibration: 0.25)

| Size | v1.1 | v2C | paired diff v2C - v1.1 [95% CI] | v2A | v2B | E5 |
|---|---|---|---|---|---|---|
| 4 | 0.280 | 0.283 | +0.003 [-0.008, +0.014] | 0.242 | 0.227 | 0.150 |
| 5 | 0.271 | 0.279 | +0.008 [-0.001, +0.016] | 0.241 | 0.220 | 0.152 |
| 6 | 0.277 | 0.282 | +0.005 [-0.003, +0.013] | 0.244 | 0.225 | 0.149 |
| 7 | 0.274 | 0.276 | +0.002 [-0.006, +0.009] | 0.242 | 0.221 | 0.153 |

### B. False Escalates, event and flagged scenarios (s3 excursion; a7 illness, flagged sessions excluded)

| Size | s3 v1.1 | s3 v2C | a7 v1.1 | a7 v2C |
|---|---|---|---|---|
| 4 | 0.291 | 0.313 | 0.305 | 0.318 |
| 5 | 0.282 | 0.303 | 0.295 | 0.309 |
| 6 | 0.283 | 0.313 | 0.300 | 0.315 |
| 7 | 0.284 | 0.302 | 0.294 | 0.303 |

### C. Detection of true decline (Escalate; s2 and a8 pooled), by crew size

| Size | v1.1 detected | v2C detected | difference (points) | v1.1 median delay (d) | v2C median delay (d) | decliners |
|---|---|---|---|---|---|---|
| 4 | 93.9% | 99.4% | +5.6 | 46.5 | 25.5 | 1600 |
| 5 | 93.6% | 99.9% | +6.2 | 48.0 | 24.0 | 2000 |
| 6 | 93.2% | 99.7% | +6.5 | 47.2 | 25.5 | 2400 |
| 7 | 93.4% | 99.9% | +6.5 | 45.0 | 24.0 | 2800 |

### D. Tracking of the true baseline-relative deviation (corr_ref, all six scenarios), v2C vs v1.1

| Size | v1.1 | v2C | paired diff [95% CI] |
|---|---|---|---|
| 4 | 0.632 | 0.787 | +0.154 [+0.150, +0.158] |
| 5 | 0.628 | 0.777 | +0.149 [+0.145, +0.153] |
| 6 | 0.623 | 0.770 | +0.147 [+0.143, +0.151] |
| 7 | 0.627 | 0.774 | +0.147 [+0.143, +0.151] |

### E. Monitor burden (episodes per person-month, all six scenarios)

| Size | v1.1 | v2C | paired diff [95% CI] |
|---|---|---|---|
| 4 | 0.310 | 0.171 | -0.140 [-0.146, -0.134] |
| 5 | 0.304 | 0.171 | -0.133 [-0.139, -0.128] |
| 6 | 0.303 | 0.173 | -0.130 [-0.135, -0.125] |
| 7 | 0.305 | 0.172 | -0.133 [-0.138, -0.128] |

### F. Pre-stated expectation: is the v2C advantage smaller at 4-5 members than at 6-7?

| Measure (v2C minus v1.1) | sizes 4-5 | sizes 6-7 | smaller at 4-5? |
|---|---|---|---|
| tracking correlation | +0.152 | +0.147 | no |
| false Escalates, benign (lower is better) | +0.005 | +0.003 | yes |
| detection rate | +5.9 points | +6.5 points | yes |

## SECONDARY: per-size recalibration

### A. False Escalates per person-month, benign scenarios (s1, s6), by crew size (target at calibration: 0.25)

| Size | v1.1 | v2C | paired diff v2C - v1.1 [95% CI] | v2A | v2B | E5 |
|---|---|---|---|---|---|---|
| 4 | 0.225 | 0.258 | +0.033 [+0.023, +0.043] | 0.242 | 0.243 | 0.150 |
| 5 | 0.218 | 0.233 | +0.015 [+0.007, +0.023] | 0.241 | 0.237 | 0.152 |
| 6 | 0.226 | 0.235 | +0.009 [+0.001, +0.016] | 0.244 | 0.240 | 0.149 |
| 7 | 0.250 | 0.227 | -0.023 [-0.030, -0.016] | 0.242 | 0.240 | 0.153 |

### B. False Escalates, event and flagged scenarios (s3 excursion; a7 illness, flagged sessions excluded)

| Size | s3 v1.1 | s3 v2C | a7 v1.1 | a7 v2C |
|---|---|---|---|---|
| 4 | 0.239 | 0.285 | 0.250 | 0.287 |
| 5 | 0.229 | 0.243 | 0.244 | 0.255 |
| 6 | 0.231 | 0.258 | 0.249 | 0.258 |
| 7 | 0.257 | 0.242 | 0.272 | 0.246 |

### C. Detection of true decline (Escalate; s2 and a8 pooled), by crew size

| Size | v1.1 detected | v2C detected | difference (points) | v1.1 median delay (d) | v2C median delay (d) | decliners |
|---|---|---|---|---|---|---|
| 4 | 84.6% | 99.4% | +14.8 | 57.0 | 28.5 | 1600 |
| 5 | 84.0% | 99.5% | +15.5 | 57.0 | 30.0 | 2000 |
| 6 | 84.3% | 99.4% | +15.1 | 58.5 | 31.5 | 2400 |
| 7 | 89.1% | 99.7% | +10.6 | 51.0 | 30.0 | 2800 |

### D. Tracking of the true baseline-relative deviation (corr_ref, all six scenarios), v2C vs v1.1

| Size | v1.1 | v2C | paired diff [95% CI] |
|---|---|---|---|
| 4 | 0.632 | 0.787 | +0.154 [+0.150, +0.158] |
| 5 | 0.628 | 0.777 | +0.149 [+0.145, +0.153] |
| 6 | 0.623 | 0.770 | +0.147 [+0.143, +0.151] |
| 7 | 0.627 | 0.774 | +0.147 [+0.143, +0.151] |

### E. Monitor burden (episodes per person-month, all six scenarios)

| Size | v1.1 | v2C | paired diff [95% CI] |
|---|---|---|---|
| 4 | 0.273 | 0.169 | -0.104 [-0.109, -0.098] |
| 5 | 0.267 | 0.168 | -0.099 [-0.105, -0.094] |
| 6 | 0.267 | 0.171 | -0.096 [-0.101, -0.091] |
| 7 | 0.287 | 0.169 | -0.118 [-0.123, -0.113] |

### F. Pre-stated expectation: is the v2C advantage smaller at 4-5 members than at 6-7?

| Measure (v2C minus v1.1) | sizes 4-5 | sizes 6-7 | smaller at 4-5? |
|---|---|---|---|
| tracking correlation | +0.152 | +0.147 | no |
| false Escalates, benign (lower is better) | +0.024 | -0.007 | yes |
| detection rate | +15.1 points | +12.8 points | no |

## G. Between-composition spread

Not estimable in this design. At body-size sensitivity 0 the generator uses sex only to draw body size, which then has no effect, so the three crews of each size gave bit-identical simulations (checked on all 100,800 matched record groups). The 12 crews are therefore 4 distinct configurations, and tables A-F use one crew per size (200 seeds x scenarios each) rather than counting replicates three times. Composition can matter only through the gamma 0.5 variant (section H), where body draws differ by crew.


## H. Body-size sensitivity (gamma 0.5 vs 0), frozen calibration, s1 and s2 (paired by crew and seed)

| Estimator | measure | gamma 0.5 minus 0 [95% CI] |
|---|---|---|
| v1.1 | s1_benign rate_esc | +0.002 [+0.001, +0.003] |
| v1.1 | s2_hidden_decline corr_ref | +0.001 [+0.001, +0.001] |
| v2C | s1_benign rate_esc | +0.002 [+0.001, +0.004] |
| v2C | s2_hidden_decline corr_ref | +0.001 [+0.001, +0.001] |
