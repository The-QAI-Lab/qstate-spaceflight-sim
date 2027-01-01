# P06 simulation pre-registration — v1.0 FROZEN 2026-12-16

Status: **frozen 2026-12-16 after founder approval of all decision items.** Any later change must be a dated amendment below, labeled post hoc if made after seeing evaluation results. The evaluation seeds (5000–5199) stay locked in `config.py` until the estimators are built and tested on development seeds. None of this has been tested against estimators. All data are SYNTHETIC.

## 1. Question
Under the generator's stated assumptions, do Levels A, B, C and the changes C1, C3, C5, C7 reduce state-estimation error, improve interval coverage and lower false-alert and miss rates relative to Q-AIM v1.0 and simple references? Results do not show transfer to real crews.

## 2. Fixed before the evaluation run
- **Generator:** `generator.py` and `config.py` as of the frozen copy. Seeds: development 1000–1049; evaluation 5000–5199 (200 crews per cell).
- **Grid:** scenarios s1–s10; crew size N ∈ {4, 8, 12}; missingness added to s1 at {5%, 20%}. **Decided 2026-12-16:** N ∈ {4, 8, 12}, cadence every 3 days (assumptions, not mission facts).
- **Estimators:** E0a v1.0 dropping missing features and renormalizing, and E0b v1.0 counting missing as zero (both run, with a weight sweep; **decided 2026-12-16**; still confirm the true rule and default weights with the Q-STATE author), E1 Level A, E2 Level A+B, E3 Level C, E4 persistence, E5 per-phase mean, E6 ablations of C1/C3/C5/C7.
- **C3 plateau rule (decided 2026-12-16, proposal values kept):** freeze the cognitive baseline when the mean of the last 4 sessions differs from the mean of the 4 before by less than 0.25 × observation SD, and at least 10 sessions have been taken; otherwise flag "baseline immature". Not tuned on any results.
- **C5 kernel priors (proposal):** exponential decay, half-life prior median 2 days, log-normal with σ = 0.7; zero-mean wide priors on effect sizes. The generator uses gamma kernels with different scales, so the estimator kernel is deliberately mismatched.
- **C7:** measurement noise floor `R ≥ se²` for the threshold feature.
- **Alert rules for metrics (proposal):** an alert is a decision label other than Proceed/Progress; a "true decline" is the generator's drift component below −3 units for a person; a "transient excursion" is the forced CO2 window. **Approved 2026-12-16 as written.**

## 3. Metrics (computed per estimator, scenario, grid cell)
Latent-state RMSE and bias; 90% interval coverage; false-alert rate and miss rate with detection delay (s2, s3); drift toward "normal" under missingness (s4); calibration of confidence against realized error; false "Progress" rate (s7); load-misattribution rate (s8); timing error (s9); correlation of confidence with staircase SE (s10). Report medians with 95% intervals across crews and the denominators. Paired comparisons use the same seed across scenarios.

## 4. Success and failure criteria
- **Decided 2026-12-16:** a claimed advantage for E2/E3 over E0 (both E0a and E0b) requires 25% fewer false alerts and 10% lower RMSE, in at least 6 of 10 scenarios, with the paired interval excluding zero. The numbers are a proposal accepted before any run.
- Report every scenario where E0, E4 or E5 wins. A null result is reported as a null result.

## 5. Analysis restrictions
No parameter or threshold is changed after the evaluation run. Any change made after seeing evaluation results is labeled post hoc. No estimator is tuned on evaluation seeds. No real or fictional astronaut records are used.

## 6. Known limitations to state in the paper
Circularity risk reduced, not removed; two domains only; crew sizes small; estimator priors partly chosen by the authors; scenario 5 tests one sign/size mismatch; no real-data validation.

## Amendments
None.
