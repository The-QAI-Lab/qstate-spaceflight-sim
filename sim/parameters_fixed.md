# P06 fixed numeric parameters (v1, 2026-12-17)
Founder-approved (Amendment 7). Proposals made by the assistant; none is literature-derived. SYNTHETIC simulation only.
Session grid: about 3 days per session (grids N = 4, 8, 12 per the frozen prereg).

## Fixed before any run
| Parameter | Value |
|---|---|
| Note threshold k | abs(z) > 2 in the person's own spread (not an alert; not calibrated) |
| Monitor rule | same direction in 2 of the last 3 sessions (D5), or cumulative detector crossing h |
| Escalate persistence rule | 4 of the last 6 sessions beyond the Monitor level on z_ref or z_phase (level calibrated) |
| Baseline-shift acceptance (D6) | 10 consecutive sessions, logged; downward moves still need a person (D7, D8) |
| Illness/injury freeze max length | 5 sessions, then sent to a person |
| Window for "recent true level" (Amendment 4) | 10 sessions |
| Re-anchor wait (D7) | not used; simulated only as a logged event |
| v1.1 placeholders | withhold below 0.5 available weight; spread floor 0.5; clip c = 3; n_init = 4 |
| Detection delay margin (Amendment 5, criterion 2) | median delay to Escalate no more than 7 days longer than v1.1 |
| Feature maturity | 8 sessions with a stable spread estimate |
| Monitor unlock | at least 2 of a domain's 3 features mature |
| Escalate unlock | all 3 of a domain's features mature |
| Safety bypass | always applies |

## Calibrated on development seeds 1000-1049 only (target 0.25 false Escalates per person-month, D21)
- cumulative detector threshold h; Escalate level; v1.1 equivalent thresholds.
- Calibrated values are logged here with a hash before evaluation seeds unlock. Structural problems found in calibration are logged as an amendment, not a quiet value change.

## Calibrated values
Not yet calibrated.

## Scenario classes (built 2026-12-17; founder-approved 2026-12-17, Amendment 8)
Defined in `config.py` as `SCENARIO_CLASS`; the 15 scenarios are the original ten plus A4-A8.
| Class | Scenarios | Use |
|---|---|---|
| benign (no injected event) | s1, s4, s5, s6, s7, s10 | calibration set for the 0.25 target (D21); false-alert denominator |
| event_no_decline | s3, s8, s9, a4, a6 | an Escalate on the injected event counts as false; false-alert denominator, not used for calibration |
| flagged | a7 | an Escalate during a reported illness/injury is not counted false; reported separately |
| decline | s2, a5, a8 | detection criterion (Amendment 5, criterion 2) |
Criterion 1 of Amendment 5 uses benign + event_no_decline (11 scenarios). Criterion 3 uses all 15.

## A4-A8 generator settings (SYNTHETIC; assumptions, not mission facts)
A4 step gain: +4 units from day 130, domain 0, persistent. A5: decline 0.07/day from day 110 to 170, then held flat (no recovery). A6: +12 units for 3 days from day 150, domain 0. A7: illness day 140 for 14 days, -8 units x person amplitude, both domains, first half of the crew, exponential recovery (tau 10 d), reported flag at those sessions. A8: 3 pre-flight sessions, decline 0.07/day from day 75, domain 0.

## Data-informed robustness family (Amendment 12; founder-approved 2026-12-18)
Class `robustness`: reported next to, not inside, the Amendment 5 bar; not used for calibration. Settings are sensitivity assumptions informed by published analog ranges (`data_informed_parameters.md`), not claims about real people.
| ID | Settings |
|---|---|
| d1_plateau_adaptation | in-flight dip rises with time constant 7 d and holds; amplitude 3.0 units in both domains (0.3 between-person SD); aftereffect 3.0 with recovery time constant 7 d |
| d3_null_co2 | CO2 effect on state scaled to 0 |
| d4_fast_recovery | baseline gamma adaptation, aftereffect time constant 7 d |
| d5_body_g0 / g05 / g10 | sex 50/50; stature and mass from ANSUR II summaries (men 1.756 m SD 0.069, 85.5 kg SD 14.2, r 0.47; women 1.628 m SD 0.064, 67.8 kg SD 11.0, r 0.53); multiplier 1 + gamma * stature z-score (pooled over the mixture), clipped to [0.2, 2.5], applied to the post-flight aftereffect and to the load effect on readings; gamma 0, 0.5, 1.0 (no published source; labeled sensitivity parameter) |
D2 (speed-only decline) is dropped: a feature-specific effect is not state in this generator, so the matched truth is ambiguous. Body size is not visible to any estimator.

## Calibrated values (Amendment 13; development seeds 1000-1049; frozen 2026-12-18, before evaluation seeds unlock)
`h` = 4.0 for every estimator (it does not affect Escalate). Escalate level L = smallest grid value (0.25 to 3.00, step 0.05) with the pooled benign false-Escalate rate at or below 0.25 per person-month. File `calibrated_params.json`, SHA-256 `9fb58a6ca12b175a185fcec796431fd9153167d9530b8cda247dbda6e8de354e` (also `calibrated_params.sha256`).
| Estimator | L | Benign rate achieved | Benign rate at placeholder L = 1.0 |
|---|---|---|---|
| E4 | 1.70 | 0.247 | 0.340 |
| E5 | 0.25 | 0.192 | 0.178 |
| v1.0a | 0.80 | 0.229 | 0.131 |
| v1.0b | 0.70 | 0.242 | 0.097 |
| v1.1 | 0.75 | 0.246 | 0.124 |
| v2A | 0.45 | 0.249 | 0.076 |
| v2B | 0.50 | 0.237 | 0.076 |
| v2C | 0.25 | 0.205 | 0.029 |
| v2C-noC3 | 0.25 | 0.198 | 0.027 |
| v2C-noC7 | 0.25 | 0.209 | 0.030 |
Note: v2C, its two ablations and E5 sit at the grid floor (L = 0.25) with achieved rates below 0.25, so they are not at an exactly matched operating point; their benign false-Escalate rate is lower than the target even at the most sensitive allowed setting. Reported as a limitation. The evaluation-seed lock is unchanged.

## Scale factors (development seeds 1000-1049, 15 scenarios; frozen 2026-12-18)
File `scales_dev.json`, SHA-256 `f276bbb6f29a4b7f215387a737469a9e359872c449e87772101d7cadbefc3c26`. One slope-through-origin factor per estimator and deviation type; used only for the secondary standardized-RMSE metric. Evaluation run: `run_eval.py eval` on seeds 5000-5199, 15 scenarios plus the six robustness scenarios, all ten estimators, plus v1.1 at its uncalibrated placeholders.

## Crew-size family (Amendment 15; founder-approved 2026-12-19)
12 fixed crews (`CREW_COUNTS` in `config.py`; 66 people, 31 women): C4a 2F2M, C4b 1F3M, C4c 3F1M, C5a 2F3M, C5b 3F2M, C5c 2F3M, C6a 3F3M, C6b 2F4M, C6c 4F2M, C7a 3F4M, C7b 4F3M, C7c 2F5M. Six base scenarios (s1, s6, s3, a7, s2, a8) at body-size sensitivity 0, plus s1 and s2 at 0.5: 96 scenario names (`CREW_SIZE_SCENARIOS`). Body size: founder-confirmed corps means as targets of the truncated draw (men 178 cm / 76 kg, women 165 cm / 58 kg), NASA stature range 157.5-190.5 cm, ANSUR II SDs and correlations assumed. No sex effect on performance. Estimators and Amendment 13 calibration unchanged. Seeds 6000-6199 locked until a ledgered run (`run_eval.py eval --family crew --amendment 15 ...`).
