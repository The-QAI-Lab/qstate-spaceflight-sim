# Plan: realistic crew-size family (v0.1, 2026-12-19) — PROPOSAL, nothing built; Amendment 15 to be written only after approval
SYNTHETIC simulation only. Nothing here is a claim about real crews. Founder request (2026-12-19): 12 mixed-sex crews, three each of 4, 5, 6 and 7 people.

## 1. Why
Real crews are small (Mars500 had 6; ISS and Artemis crews are 4-7), while the evaluation used 8. The v2.0 rungs B and C pool exposure effects across the crew and shrink toward priors, so fewer members mean less pooled information. The result at n = 8 may not transfer. This family tests that transfer with estimators, priors and thresholds unchanged.

## 2. The 12 crews (fixed compositions; F = female, M = male; each crew has at least one of each; proposal, editable)
| Crew | Size | F | M | | Crew | Size | F | M |
|---|---|---|---|---|---|---|---|---|
| C4a | 4 | 2 | 2 | | C6a | 6 | 3 | 3 |
| C4b | 4 | 1 | 3 | | C6b | 6 | 2 | 4 |
| C4c | 4 | 3 | 1 | | C6c | 6 | 4 | 2 |
| C5a | 5 | 2 | 3 | | C7a | 7 | 3 | 4 |
| C5b | 5 | 3 | 2 | | C7b | 7 | 4 | 3 |
| C5c | 5 | 2 | 3 | | C7c | 7 | 2 | 5 |
66 people, 31 women (47%). Composition is fixed; body dimensions and all trajectories vary by seed. No sex effect on performance is modeled (there is no source for one); sex only sets the body-size draw, which has no effect at the default sensitivity (gamma 0), and a gamma 0.5 variant is the sensitivity check.

## 3. Body-size input (updated 2026-12-19 with the founder's figures)
Founder instruction: use the astronaut-corps averages from the pasted table. **Means:** men 178 cm and 76 kg, women 165 cm and 58 kg (the table's "historical corps averages", founder-confirmed). **Range:** stature truncated to the NASA selection limits 157.5-190.5 cm (founder-confirmed). **Spread and correlation:** the table gives no SDs, so the ANSUR II within-sex SDs and stature-mass correlations stay (men 6.9 cm, 14.2 kg, r 0.47; women 6.4 cm, 11.0 kg, r 0.53); this is an assumption, labeled as such, with the ANSUR means replaced by the corps means. Truncation makes the realized SD smaller than the ANSUR value, most for women at the lower limit. Implementation note: the corps means are targets for the TRUNCATED draws; the generator solves the pre-truncation means (stature by bisection, mass through the stature-mass correlation) so the realized means hit the targets, the realized SDs are smaller than the ANSUR SDs, and the realized stature-mass correlation is lower than nominal (range restriction; about 0.44 for women against 0.53). Mass still feeds no estimator or effect and is recorded only; stature feeds the gamma-0.5 sensitivity variant. The earlier ANSUR-mean draw (Amendment 12 family) is left unchanged.

## 4. Scenarios and estimators
Six representative scenarios from the 15: s1 benign and s6 short preflight (benign), s3 transient excursion (event, no decline), a7 illness flag (flagged), s2 hidden decline and a8 immature baseline (decline). All 10 estimators plus v1.1 at its placeholders. 12 crews x 6 scenarios x 200 seeds = 14,400 simulations (about 1.5 h on this machine at the earlier speed).

## 5. Seeds and calibration
- Evaluation seeds: the fresh confirmatory block 6000-6199 (never used), unlocked only by the ledgered run. Seeds 5000-5199 are already used and stay exploratory.
- **Primary analysis: frozen calibration** (Escalate levels from Amendment 13, set at n = 8). This tests transfer and may give a different false-alarm rate at small n, which is a result.
- **Secondary analysis: recalibrate L per crew size** on development seeds 1000-1049 with the Amendment 13 rule applied to the benign scenarios in this family (s1, s6) for each of the four sizes; report both.

## 6. Reading the results (no new pass/fail bar; stated before the run)
Report, per crew size and pooled over crews: false Escalates per person-month (benign and event scenarios), detection and median delay (decline scenarios), baseline-relative correlation, Monitor burden, always as paired v2C minus v1.1 differences with 95% bootstrap intervals over seeds. Pre-stated expectation (a hypothesis to test): the rung B and C advantage shrinks at n = 4 and 5 because the crew-pooled exposure effects are estimated from fewer people. Crew compositions (three per size) are treated as fixed, so between-composition variation is shown but not generalized. The Amendment 5 bar is not re-opened.

## 7. Generator changes (after approval; defaults leave the 15 and the robustness family bit-identical)
`crew_sex` (explicit 0/1 tuple, overrides the random sex draw), `stature_range` (truncation, default off), scenario names `c4a_s1` and so on registered in a new `CREW_SIZE_SCENARIOS` dict with class `robustness`, tests for composition, truncation limits, and bit-identity of existing scenarios; run only through `run_eval.py` with the amendment number and reason (ledger).

## 8. What the pasted research notes change (and do not change)
Verified against primary text: Dev et al. 2024 Table 1 (the means and SDs you pasted match), mission-phase slowing on some tasks with residual practice effects on others (Abstract Matching and Matrix Reasoning faster over time), Barger et al. 2014 (3.8% of 1,063 shuttle days and 9.1% of 3,248 ISS days of actigraphy lost; devices removed for every EVA and sometimes for other duties or exercise), Basner 2020 (46 participants, 15 versions, 10 tests, three administration schedules), Mars500 (6 healthy men, 520 days). Not verified: the Mars500 coverage figures (98.02%, 4.39 million minutes) and "888 completed vigilance tests" (in the paper I read, 888 refers to visual-analogue scale completions); the NASA/CSA height and weight table; the 13- and 25-month NASA request times; the sensor-drift sources (none paired with astronaut ground truth, as the notes themselves say).
Use: (a) Barger gives a real anchor for event-linked missingness; scenario s4 already has random plus informative missingness but not EVA-linked blocks; (b) Dev Table 1 gives astronaut between-person spread for the cognitive features, but not within-person variability or feature covariance, so the generator's within-person noise remains an assumption; (c) F01-F12 map as: F01, F02/F03 (partly), F07, F09 (partly) exist in the 15 scenarios; **new and not built:** sensor drift (F04-F06), imperfect practice correction (F08), physiological-versus-cognitive disagreement (F11), combined failures (F12). These belong to a later amendment after this one, and sensor-drift rates would be labeled assumptions.
Founder confirmation (2026-12-19): the pasted data are what the founder was able to confirm, and the founder is a student and researcher at UNC Chapel Hill. These are treated as founder-confirmed inputs. My own independent check reproduced the Dev, Barger, Basner 2020 and Mars500 (6 men, 520 days) facts but not the Mars500 coverage figures or the "888 vigilance tests" wording; none of those figures enters a generator parameter, and they should be cited only after checking the exact source paper.

## 9. Open choices for the founder
1. The sex table in section 2 (or your own).
2. Frozen calibration as primary with per-size recalibration as secondary.
3. The six-scenario subset (or all 15; about 3.5 h).
(Stature truncation is now on and the corps averages are used, per the founder's instruction.)
