"""P06 simulation configuration (S0). ALL OUTPUT IS SYNTHETIC.

Scenario names follow model_spec.md section 5 (1-10). Values here are generator
settings (ground truth), not estimator settings, and not facts about real missions.
"""
from dataclasses import dataclass, replace
import os

PHASES = ["pre", "early", "mid", "late", "early_post", "late_post"]
PHASE_DAYS = [60, 30, 90, 60, 30, 60]          # assumption, not a mission claim
EXPOSURES = ["co2", "sleep_deficit", "noise", "dose", "load"]
DOMAINS = ["decision_capacity", "recovery"]     # two-domain start (plan section 3.1)

# Features: 0-2 belong to domain 0, 3-5 to domain 1. Feature 0 is an adaptive-threshold
# task (carries its own standard error). Features 0-2 show practice effects.
FEATURE_DOMAIN = (0, 0, 0, 1, 1, 1)
FEATURE_LOADING = (1.0, 0.9, 1.1, 1.0, 0.8, 1.2)
FEATURE_PRACTICE = (True, True, True, False, False, False)
FEATURE_LOAD_MEAS = (False, True, True, False, False, False)  # load shifts these readings, not capacity
THRESHOLD_FEATURE = 0

# Seed discipline (plan rule 4): develop on DEV seeds; EVAL seeds are locked until the
# prereg is frozen and P06_EVAL_UNLOCK=1 is set deliberately.
DEV_SEEDS = range(1000, 1050)
EVAL_SEEDS = range(5000, 5200)
# Fresh confirmatory block for any rerun after estimator or bar changes (RUN_LOG.md). Locked by its own switch,
# P06_CONFIRM_UNLOCK=1, which run_eval.py sets only after the run ledger check passes. 5000-5199 are USED (exploratory only).
CONFIRM_SEEDS = range(6000, 6200)


def check_seed(seed: int) -> None:
    if seed in EVAL_SEEDS and os.environ.get("P06_EVAL_UNLOCK") != "1":
        raise PermissionError(
            "Evaluation seeds are locked until the prereg is frozen "
            "(set P06_EVAL_UNLOCK=1 deliberately). Use DEV_SEEDS for development.")
    if seed in CONFIRM_SEEDS and os.environ.get("P06_CONFIRM_UNLOCK") != "1":
        raise PermissionError("Confirmatory seeds are locked until a ledgered run authorizes them (P06_CONFIRM_UNLOCK=1).")


@dataclass(frozen=True)
class SimConfig:
    n_crew: int = 8
    cadence_days: int = 3
    n_pre_sessions: int = 20          # last n*cadence days of the pre phase
    # latent dynamics
    base_mean: float = 100.0
    base_sd: float = 10.0
    ar_phi: float = 0.85              # daily AR(1)
    ar_sd: float = 3.0
    adapt_amp: tuple = (5.0, 6.0)     # in-flight adaptation dip per domain (gamma-shaped bump)
    adapt_peak_day: float = 25.0
    post_amp: tuple = (3.0, 4.0)      # post-flight aftereffect
    post_tau: float = 20.0
    decline_slope: float = 0.0        # units/day persistent decline (scenario 2)
    decline_start: int = 110
    decline_domains: tuple = (0,)
    decline_end: int = None           # A5: decline stops here and the level is held (no recovery)
    # injected events (A4, A6, A7); all default off, so the original ten scenarios are unchanged
    step_gain: tuple = None           # A4: (day, amount) persistent upward step, domain 0
    pr_spike: tuple = None            # A6: (day, duration, amount) short upward spike, domain 0
    illness: tuple = None             # A7: (day, duration, amount, recovery_tau) first half of crew, both domains
    # exposures
    exposure_effect_scale: float = 1.0   # <0 flips sign; 0 removes (scenarios 5, 7)
    lag_scale: float = 1.0               # multiplies true kernel scale (scenario 9)
    co2_rate: float = 1 / 60             # random excursions per flight day
    forced_co2: tuple = None             # (day, duration, magnitude)
    load_spike: tuple = None             # (day, duration, amplitude)
    load_on_state: float = 0.0
    load_on_meas: float = 0.0            # units per unit lagged load, on FEATURE_LOAD_MEAS
    # measurement
    obs_sd: float = 3.0
    practice_amp: float = 4.0
    practice_tau: float = 8.0            # sessions
    thr_se: float = 2.0
    thr_regimes: bool = False            # scenario 10: precise vs noisy staircases
    # missingness
    p_random: float = 0.05
    burst_rate: float = 0.0              # per session, domain-1 features jointly
    p_informative: float = 0.0           # base rate; probability rises as state worsens
    informative_k: float = 1.0
    delay_mean: float = 0.0              # days, domain-1 features
    # data-informed robustness family (D1, D3, D4, D5); all default off, so the 15 scenarios are unchanged
    adapt_shape: str = "gamma"           # "plateau": in-flight dip rises with time constant plateau_tau and stays flat
    plateau_tau: float = 7.0             # days
    co2_scale: float = 1.0               # multiplies the CO2 effect on state (0 = null)
    body_size: bool = False              # draw sex, stature, mass per crew member (ANSUR II summaries)
    body_gamma: float = 0.0              # sensitivity of aftereffect and load effect to stature z-score (assumption)
    female_frac: float = 0.5             # assumption, configurable
    # crew-size family (Amendment 15); all default off
    crew_sex: tuple = None               # explicit 0/1 (1 = female) per crew member; overrides the random sex draw
    stature_range: tuple = None          # (low_m, high_m) truncation of the stature draw
    body_means: str = "ansur"            # "corps": founder-confirmed astronaut-corps means with ANSUR SDs


_BASE = SimConfig()
SCENARIOS = {
    "s1_benign": _BASE,
    "s2_hidden_decline": replace(_BASE, decline_slope=0.07),
    "s3_transient_excursion": replace(_BASE, co2_rate=0.0, forced_co2=(150, 5, 3.0)),
    "s4_sensor_loss": replace(_BASE, burst_rate=0.03, p_informative=0.08, delay_mean=2.0),
    "s5_misspecified_effect": replace(_BASE, exposure_effect_scale=-0.5),
    "s6_short_preflight": replace(_BASE, n_pre_sessions=4),
    "s7_practice_only": replace(_BASE, adapt_amp=(0.0, 0.0), post_amp=(0.0, 0.0),
                                exposure_effect_scale=0.0, co2_rate=0.0, practice_amp=8.0),
    "s8_load_spike": replace(_BASE, load_spike=(200, 7, 3.0), load_on_meas=1.0),
    "s9_delayed_exposure": replace(_BASE, co2_rate=0.0, forced_co2=(150, 5, 3.0), lag_scale=3.0),
    "s10_threshold_noise": replace(_BASE, thr_regimes=True),
    # Amendment 1 scenarios (approved 2026-12-16)
    "a4_step_gain": replace(_BASE, step_gain=(130, 4.0)),
    "a5_decline_plateau": replace(_BASE, decline_slope=0.07, decline_start=110, decline_end=170),
    "a6_pr_spike": replace(_BASE, pr_spike=(150, 3, 12.0)),
    "a7_illness_flag": replace(_BASE, illness=(140, 14, 8.0, 10.0)),
    "a8_immature_baseline": replace(_BASE, n_pre_sessions=3, decline_slope=0.07, decline_start=75),
}

# Scenario classes for the Amendment 5 denominators (assistant's build-time proposal, 2026-12-17;
# founder may change before any run). benign = no injected event (also the calibration set, D21);
# event_no_decline = an injected non-decline event, an Escalate on it counts as false;
# flagged = an Escalate during a reported illness is not counted false; decline = true decline present.
SCENARIO_CLASS = {
    "s1_benign": "benign", "s4_sensor_loss": "benign", "s5_misspecified_effect": "benign",
    "s6_short_preflight": "benign", "s7_practice_only": "benign", "s10_threshold_noise": "benign",
    "s3_transient_excursion": "event_no_decline", "s8_load_spike": "event_no_decline",
    "s9_delayed_exposure": "event_no_decline", "a4_step_gain": "event_no_decline",
    "a6_pr_spike": "event_no_decline",
    "a7_illness_flag": "flagged",
    "s2_hidden_decline": "decline", "a5_decline_plateau": "decline", "a8_immature_baseline": "decline",
}


# Data-informed robustness family (Amendment 12). Ranges from published analog studies (data_informed_parameters.md);
# these are sensitivity settings, not claims about real people. Reported next to, not inside, the Amendment 5 bar.
SENSITIVITY_SCENARIOS = {
    "d1_plateau_adaptation": replace(_BASE, adapt_shape="plateau", adapt_amp=(3.0, 3.0), post_amp=(3.0, 3.0), post_tau=7.0),
    "d3_null_co2": replace(_BASE, co2_scale=0.0),
    "d4_fast_recovery": replace(_BASE, post_tau=7.0),
    "d5_body_g0": replace(_BASE, body_size=True, body_gamma=0.0),
    "d5_body_g05": replace(_BASE, body_size=True, body_gamma=0.5),
    "d5_body_g10": replace(_BASE, body_size=True, body_gamma=1.0),
}
ROBUSTNESS_CLASS = {k: "robustness" for k in SENSITIVITY_SCENARIOS}
ALL_SCENARIOS = {**SCENARIOS, **SENSITIVITY_SCENARIOS}

# Observed ANSUR II summaries (data_public/ansur2; US Army sample, not astronauts): stature m (mean, SD),
# mass kg (mean, SD), within-sex correlation of stature and mass.
ANSUR_SUMMARY = {"male": {"stature": (1.756, 0.069), "mass": (85.5, 14.2), "corr": 0.47},
                 "female": {"stature": (1.628, 0.064), "mass": (67.8, 11.0), "corr": 0.53}}
# Founder-confirmed astronaut-corps averages (2026-12-19; men 178 cm / 76 kg, women 165 cm / 58 kg) are the TARGET MEANS of the
# drawn crew AFTER truncation to the NASA selection range 157.5-190.5 cm (founder-confirmed). The ANSUR II SDs and stature-mass
# correlations are kept as an ASSUMPTION (the table gives no SDs). Truncation would shift the means, so the pre-truncation
# parameters are solved so the truncated draws hit the targets (stature by bisection, mass through the correlation).
import math
NASA_STATURE_RANGE = (1.575, 1.905)
CORPS_TARGET = {"male": {"stature": (1.78, 0.069), "mass": (76.0, 14.2), "corr": 0.47},
                "female": {"stature": (1.65, 0.064), "mass": (58.0, 11.0), "corr": 0.53}}


def _trunc_mean_z(mu, sd, lo, hi):
    """E[z] of a normal(mu, sd) truncated to [lo, hi], z = (x - mu)/sd."""
    a, b = (lo - mu) / sd, (hi - mu) / sd
    phi = lambda x: math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)
    Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    return (phi(a) - phi(b)) / (Phi(b) - Phi(a))


def _solve_corps(target, lo, hi):
    out = {}
    for sex, t in target.items():
        m, sd = t["stature"]; lo_, hi_ = m - 0.5, m + 0.5
        for _ in range(80):                                     # bisection on the pre-truncation mean
            mid = 0.5 * (lo_ + hi_)
            if mid + sd * _trunc_mean_z(mid, sd, lo, hi) < m: lo_ = mid
            else: hi_ = mid
        mu = 0.5 * (lo_ + hi_); ez = _trunc_mean_z(mu, sd, lo, hi)
        msd = t["mass"][1]
        out[sex] = {"stature": (mu, sd), "mass": (t["mass"][0] - msd * t["corr"] * ez, msd), "corr": t["corr"]}
    return out


CORPS_SUMMARY = _solve_corps(CORPS_TARGET, *NASA_STATURE_RANGE)   # pre-truncation parameters used by the generator
BODY_MULT_CLIP = (0.2, 2.5)


# ---- Amendment 15: realistic crew-size family -------------------------------------------------------------------------
# 12 fixed mixed-sex crews (F, M counts); sex order within a crew is alternating, starting with the majority sex.
CREW_COUNTS = {"C4a": (2, 2), "C4b": (1, 3), "C4c": (3, 1), "C5a": (2, 3), "C5b": (3, 2), "C5c": (2, 3),
               "C6a": (3, 3), "C6b": (2, 4), "C6c": (4, 2), "C7a": (3, 4), "C7b": (4, 3), "C7c": (2, 5)}
CREW_BASE_SCENARIOS = ["s1_benign", "s6_short_preflight", "s3_transient_excursion", "a7_illness_flag",
                       "s2_hidden_decline", "a8_immature_baseline"]
CREW_G05_BASE = ["s1_benign", "s2_hidden_decline"]          # body-size sensitivity variant (gamma 0.5)


def crew_sex_tuple(name: str) -> tuple:
    nf, nm = CREW_COUNTS[name]
    f, m, out = nf, nm, []
    while f or m:
        first_f = f >= m
        for want_f in ((True, False) if first_f else (False, True)):
            if want_f and f: out.append(1); f -= 1
            elif (not want_f) and m: out.append(0); m -= 1
    return tuple(out)


CREW_SIZE_SCENARIOS = {}
CREW_INFO = {}
for _crew in CREW_COUNTS:
    for _b in CREW_BASE_SCENARIOS:
        for _g, _suf in ((0.0, ""), (0.5, "_g05")):
            if _g > 0 and _b not in CREW_G05_BASE:
                continue
            _n = f"{_crew}_{_b}{_suf}"
            CREW_SIZE_SCENARIOS[_n] = replace(SCENARIOS[_b], n_crew=sum(CREW_COUNTS[_crew]), body_size=True, body_gamma=_g,
                                              crew_sex=crew_sex_tuple(_crew), stature_range=NASA_STATURE_RANGE,
                                              body_means="corps")
            CREW_INFO[_n] = {"crew": _crew, "size": sum(CREW_COUNTS[_crew]), "base": _b, "gamma": _g}
ALL_SCENARIOS.update(CREW_SIZE_SCENARIOS)


def scenario_class(name: str) -> str:
    """Class of the scenario. Crew-size scenarios take the class of their base scenario (benign, event_no_decline, flagged, decline)."""
    if name in CREW_INFO:
        return SCENARIO_CLASS[CREW_INFO[name]["base"]]
    return SCENARIO_CLASS.get(name) or ROBUSTNESS_CLASS[name]


def make_config(scenario: str, **overrides) -> SimConfig:
    return replace(ALL_SCENARIOS[scenario], **overrides)
