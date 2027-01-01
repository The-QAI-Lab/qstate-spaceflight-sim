# Plan: data-informed sensitivity family and body-size covariates (v0.1, 2026-12-18) — PROPOSAL, nothing built
Inputs: `data_informed_parameters.md` (published analog effects) and `data_public/ansur2/` (body dimensions). SYNTHETIC simulation only; the published numbers set plausible RANGES, they do not validate Q-STATE or Q-AIM. Amendment to be written only after you approve; no evaluation seed is touched.

## 1. Rules that keep this safe
- Original ten and A4-A8 stay bit-identical (existing hash test). New settings default to "off"; any new random draw uses a fifth RNG stream (`SeedSequence(seed).spawn(5)[4]`, whose first four children equal today's), so the 15 scenarios do not change.
- The new family is a ROBUSTNESS analysis reported next to, not inside, the Amendment 5 pass criteria (so the bar is not moved after the fact). Founder decision 1.
- Estimators are not changed, not retuned, and do not see body size (heterogeneity they must absorb). Thresholds calibrated on the benign set (Amendment 6) are reused as is.
- Calibration and the evaluation run happen once, after this family is defined, so no scenario is added after results are seen.

## 2. Scenarios (settings are my proposals; ranges come from the published values)
| ID | What changes | Setting | Why |
|---|---|---|---|
| D1 plateau adaptation | in-flight dip rises with time constant 7 d and stays flat; recovery time constant 7 d | amplitude 3.0 units in both domains (0.3 between-person SD, mid of -0.23 to -0.37) | published slowing appears early and plateaus; recovery within 15 d |
| D3 null CO2 | CO2 has no effect on state | CO2 effect scale 0 | published bed rest + CO2 showed no extra CO2 effect; checks estimators do not invent an exposure effect |
| D4 fast recovery | baseline gamma adaptation, shorter aftereffect | post time constant 7 d (config already exists) | recovery within 15 d |
| D5 body size | crew drawn with sex-specific stature and mass; post-flight aftereffect and load sensitivity scale with stature | gamma = 0 (null), 0.5, 1.0 sweep; see section 3 | tests robustness to structured person-to-person heterogeneity |
Dropped for now: D2 speed-only decline. In this generator a feature-specific effect is not state, so the matched truth is ambiguous (is a speed-only fall a capacity decline?). Needs a truth definition first; keep as future work.

## 3. Body-size covariates (D5)
- Crew draws: sex per person (default 50/50, an assumption, configurable); stature and mass from sex-specific bivariate normals fitted to ANSUR II summaries (no individual record used): men stature 1.756 m (SD 0.069), mass 85.5 kg (SD 14.2), correlation 0.47; women 1.628 m (SD 0.064), 67.8 kg (SD 11.0), correlation 0.53. Observed, not assumed. Caveat: military sample.
- Effect: sensitivity multiplier m_i = 1 + gamma * z_i, with z_i the person's stature z-score within the pooled draw; applied to the post-flight aftereffect amplitude and to the load effect on readings. gamma has NO published source: it is a labeled sensitivity parameter, swept 0, 0.5, 1.0.
- Reporting-only gravity-load table (math, not simulation): hydrostatic heart-to-foot pressure by body size, assuming heart-to-foot distance = 0.686 x stature (ratio from the earlier 1.2 m example, ASSUMPTION), density 1050 kg/m3: small woman (1.53 m) 81 / 31 / 13 mmHg; median woman (1.63 m) 86 / 33 / 14; median man (1.76 m) 93 / 35 / 15; tall man (1.87 m) 99 / 38 / 16 (Earth / Mars 0.38 g / Moon 0.165 g). Arithmetic from stated assumptions; the 0.686 ratio is not from a source.

## 4. Metrics and reading
Same harness (matched truths, Escalate-only false alerts, detection), same pairing across seeds. Per scenario report whether the Amendment 5 criteria direction holds for v2.0 vs v1.1 and by how much; for D5, report results by gamma and by body-size tercile (false-Escalate rate and detection by stature tercile). Findings stated as robustness or sensitivity, not as proof of benefit on real people.

## 5. Build and test steps (after approval)
1. Config fields (default off): adaptation shape, CO2 effect scale, crew sex mix, body-size sensitivity gamma. Generator: plateau shape, CO2 scale, body-size draw on the fifth stream, per-person multiplier; save sex, stature, mass in SimData.
2. Tests: original 15 bit-identical; plateau reaches and holds amplitude; null CO2 leaves CO2-explained component at zero; sampled stature and mass match ANSUR summaries within sampling error; gamma = 0 reproduces the D1/D4 crews exactly; multiplier scales aftereffect as specified.
3. Add D1, D3, D4, D5 (gamma sweep) to `SCENARIOS` with class labels (all "no decline" classes except as noted) in `parameters_fixed.md`.
4. Amendment 12 to the prereg (before calibration and evaluation).

## 6. Open items
Sex mix default; whether to pool or stratify the stature z-score by sex; the heart-to-foot ratio (needs a source such as NASA RP-1304 or the Anthropometric Source Book before anyone quotes it); whether gamma should differ for aftereffect and load.
