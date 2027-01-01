"""P06 synthetic-crew generator (S1). ALL OUTPUT IS SYNTHETIC.

Structurally different from the planned estimators: gamma-shaped adaptation bump, tanh
saturating exposure effects with gamma lag kernels, heavy-tailed (t, df=4) observation noise,
informative missingness. Ground truth is returned alongside observations.

Decomposition (exact, tested): x_total = base + adapt + drift + event + expl + ar  (daily, per person/domain).
"""
import json
from dataclasses import dataclass, asdict
import numpy as np
from config import (PHASES, PHASE_DAYS, EXPOSURES, FEATURE_DOMAIN, FEATURE_LOADING,
                    FEATURE_PRACTICE, FEATURE_LOAD_MEAS, THRESHOLD_FEATURE,
                    SimConfig, check_seed, ANSUR_SUMMARY, CORPS_SUMMARY, BODY_MULT_CLIP)

LAUNCH = PHASE_DAYS[0]
LANDING = LAUNCH + sum(PHASE_DAYS[1:4])
N_DAYS = sum(PHASE_DAYS)
# exposure -> domain effect sizes (generator truth, units of state); [domain][exposure]
EFFECT = np.array([[-4.0, -3.0, 0.0, 0.0, 0.0],
                   [0.0, -3.0, -2.0, -3.0, 0.0]])
EFFECT_SCALE = np.array([1.5, 1.5, 1.5, 0.5, 1.5])      # tanh saturation scale per exposure
KERNEL_THETA = np.array([1.5, 1.0, 1.0, 0.0, 1.5])      # gamma scale in days; 0 = no lag


def gamma_kernel(theta: float, length: int = 30, shape: float = 2.0) -> np.ndarray:
    """Causal lag kernel, sums to 1. theta<=0 gives an identity (no lag)."""
    if theta <= 0:
        k = np.zeros(length); k[0] = 1.0
        return k
    s = np.arange(length, dtype=float)
    h = s ** (shape - 1) * np.exp(-s / theta)
    return h / h.sum()


def lag(series: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Causal convolution along the last axis: out[t] = sum_s h[s] * series[t-s]."""
    out = np.zeros_like(series, dtype=float)
    for s, h in enumerate(kernel):
        if h == 0:
            continue
        if s == 0:
            out += h * series
        else:
            out[..., s:] += h * series[..., :-s]
    return out


@dataclass
class SimData:
    cfg: SimConfig
    seed: int
    session_day: np.ndarray       # [T]
    phase: np.ndarray             # [T] index into PHASES
    n_session: np.ndarray         # [T] session count from first session
    x: np.ndarray                 # [N,T,D] true latent state at sessions
    x_parts: dict                 # base, adapt, drift, expl, ar  (each [N,T,D], base broadcast)
    expl_by_exposure: np.ndarray  # [N,T,D,J]
    e_daily: np.ndarray           # [N,Days,J] raw exposures
    e_lagged_session: np.ndarray  # [N,T,J] lagged exposures at sessions (generator kernels)
    practice: np.ndarray          # [T,K] practice component actually added to readings
    load_meas_shift: np.ndarray   # [N,T,K]
    y_clean: np.ndarray           # [N,T,K] readings before noise/missingness
    y: np.ndarray                 # [N,T,K] observed (NaN where missing)
    missing: np.ndarray           # [N,T,K] bool
    se: np.ndarray                # [N,T,K] staircase SE (NaN for non-threshold features)
    arrival_day: np.ndarray       # [N,T,K] day the reading becomes available
    truth: dict
    illness_flag: np.ndarray = None   # [N,T] bool: a reported illness/injury at the session (A7)
    body: dict = None                 # D5: sex (1 = female), stature_m, mass_kg, mult [N]; None when not drawn

    def save(self, path: str) -> None:
        np.savez_compressed(path, **{k: getattr(self, k) for k in (
            "session_day", "phase", "n_session", "x", "e_daily", "e_lagged_session", "y", "missing",
            "se", "arrival_day", "y_clean", "illness_flag")})
        with open(path + ".meta.json", "w") as f:
            json.dump({"SYNTHETIC": True, "seed": self.seed, "cfg": asdict(self.cfg),
                       "truth": self.truth}, f, indent=2, default=str)


def _session_days(cfg: SimConfig) -> np.ndarray:
    c = cfg.cadence_days
    pre = np.arange(LAUNCH - cfg.n_pre_sessions * c, LAUNCH, c)
    rest = np.arange(LAUNCH, N_DAYS, c)
    return np.concatenate([pre, rest]).astype(int)


def generate(cfg: SimConfig, seed: int) -> SimData:
    check_seed(seed)
    # independent streams so the same seed gives the same crew across scenarios (paired comparison)
    _ss = np.random.SeedSequence(seed).spawn(5)       # children 0-3 are identical to spawn(4); child 4 is body size only
    rngE, rngL, rngO, rngM = [np.random.default_rng(c) for c in _ss[:4]]
    rngB = np.random.default_rng(_ss[4])
    N, D, J, K = cfg.n_crew, 2, len(EXPOSURES), len(FEATURE_DOMAIN)
    day = np.arange(N_DAYS)
    in_flight = (day >= LAUNCH) & (day < LANDING)

    # ---- exposures (daily) ----
    rng = rngE
    e = np.zeros((N, N_DAYS, J))
    person_amp = rng.uniform(0.7, 1.0, size=(N, 1))
    # co2: baseline + random crew-wide excursions + optional forced excursion
    co2 = 0.5 + 0.1 * rng.standard_normal((N, N_DAYS))
    crew_events = np.zeros(N_DAYS)
    for d0 in day[in_flight]:
        if rng.random() < cfg.co2_rate:
            dur = int(rng.integers(2, 7)); mag = rng.uniform(1.0, 3.0)
            crew_events[d0:d0 + dur] = np.maximum(crew_events[d0:d0 + dur], mag)
    if cfg.forced_co2:
        d0, dur, mag = cfg.forced_co2
        crew_events[d0:d0 + dur] = np.maximum(crew_events[d0:d0 + dur], mag)
    e[:, :, 0] = co2 + person_amp * crew_events[None, :] * in_flight[None, :]
    # sleep deficit (hours): AR(1), higher in flight
    sl = np.zeros((N, N_DAYS)); sl[:, 0] = 0.3
    for t in range(1, N_DAYS):
        mean = 1.0 if in_flight[t] else 0.3
        sl[:, t] = mean + 0.8 * (sl[:, t - 1] - mean) + 0.3 * rng.standard_normal(N)
    e[:, :, 1] = np.maximum(sl, 0)
    # noise events (sparse spikes in flight)
    e[:, :, 2] = (rng.random((N, N_DAYS)) < 0.05) * in_flight[None, :] * rng.uniform(1, 2, (N, N_DAYS))
    # dose: cumulative, 0 pre, flat after landing
    rate = np.where(in_flight, 1.0 / (LANDING - LAUNCH), 0.0)
    e[:, :, 3] = np.cumsum(rate)[None, :]
    # load: AR(1) around 0 plus optional spike
    ld = np.zeros((N, N_DAYS))
    for t in range(1, N_DAYS):
        ld[:, t] = 0.8 * ld[:, t - 1] + 0.3 * rng.standard_normal(N)
    if cfg.load_spike:
        d0, dur, amp = cfg.load_spike
        ld[:, d0:d0 + dur] += person_amp * amp
    e[:, :, 4] = ld

    # ---- lagged exposures and exposure-driven state effects ----
    e_lag = np.zeros_like(e)
    for j in range(J):
        e_lag[:, :, j] = lag(e[:, :, j], gamma_kernel(KERNEL_THETA[j] * cfg.lag_scale))
    # baseline-subtract the preflight level so exposure effects are about excursions from home
    pre_ref = e_lag[:, :LAUNCH].mean(axis=1, keepdims=True)
    contrib = np.tanh((e_lag - pre_ref) / EFFECT_SCALE)                # [N,Days,J]
    expl_j = (cfg.exposure_effect_scale * EFFECT[None, None, :, :] * contrib[:, :, None, :])  # [N,Days,D,J]
    expl_j = expl_j.copy()
    if cfg.co2_scale != 1.0:
        expl_j[:, :, :, 0] *= cfg.co2_scale
    expl_j[:, :, 0, 4] += cfg.load_on_state * contrib[:, :, 4]            # optional load->capacity path
    expl = expl_j.sum(axis=3)                                             # [N,Days,D]

    # ---- body size (D5): own random stream, so no other component changes ----
    body = None; mult = np.ones(N)
    if cfg.body_size:
        f = cfg.female_frac
        female = rngB.random(N) < f                       # always drawn, so the stream layout is unchanged
        if cfg.crew_sex is not None:
            assert len(cfg.crew_sex) == N, "crew_sex must have one entry per crew member"
            female = np.asarray(cfg.crew_sex, bool)
        summ = CORPS_SUMMARY if cfg.body_means == "corps" else ANSUR_SUMMARY
        mf, mm = summ["female"], summ["male"]
        stature = np.zeros(N); mass = np.zeros(N)
        for i in range(N):
            s = mf if female[i] else mm
            while True:
                z1, z2 = rngB.standard_normal(2); r = s["corr"]
                st = s["stature"][0] + s["stature"][1] * z1
                if cfg.stature_range is None or cfg.stature_range[0] <= st <= cfg.stature_range[1]:
                    break                                   # rejection sampling inside the selection range
            stature[i] = st
            mass[i] = s["mass"][0] + s["mass"][1] * (r * z1 + np.sqrt(1 - r * r) * z2)
        mu = f * mf["stature"][0] + (1 - f) * mm["stature"][0]
        var = (f * mf["stature"][1] ** 2 + (1 - f) * mm["stature"][1] ** 2
               + f * (1 - f) * (mm["stature"][0] - mf["stature"][0]) ** 2)
        zst = (stature - mu) / np.sqrt(var)
        mult = np.clip(1.0 + cfg.body_gamma * zst, *BODY_MULT_CLIP)
        body = {"female": female.astype(int), "stature_m": stature, "mass_kg": mass, "mult": mult, "z_stature": zst}

    # ---- latent components ----
    rng = rngL
    base = cfg.base_mean + cfg.base_sd * rng.standard_normal((N, 1, D))
    person_scale = np.exp(0.25 * rng.standard_normal((N, 1, D)))
    ar_sd = cfg.ar_sd * np.exp(0.25 * rng.standard_normal((N, 1, D)))
    ar = np.zeros((N, N_DAYS, D)); ar[:, 0] = ar_sd[:, 0] * rng.standard_normal((N, D))
    for t in range(1, N_DAYS):
        ar[:, t] = cfg.ar_phi * ar[:, t - 1] + ar_sd[:, 0] * np.sqrt(1 - cfg.ar_phi ** 2) * rng.standard_normal((N, D))
    tf = np.clip(day - LAUNCH, 0, None).astype(float)
    if cfg.adapt_shape == "plateau":
        bump = (1.0 - np.exp(-tf / cfg.plateau_tau)) * in_flight                       # rises, then holds at 1
    else:
        bump = (tf / cfg.adapt_peak_day) * np.exp(1 - tf / cfg.adapt_peak_day) * in_flight   # peaks at 1
    tp = np.clip(day - LANDING, 0, None).astype(float)
    after = np.exp(-tp / cfg.post_tau) * (day >= LANDING)
    A = np.array(cfg.adapt_amp)[None, None, :]; B = np.array(cfg.post_amp)[None, None, :]
    Bm = (B * person_scale) * (mult[:, None, None] if cfg.body_size else 1.0)
    adapt = -(A * person_scale) * bump[None, :, None] - Bm * after[None, :, None]
    drift = np.zeros((N, N_DAYS, D))
    if cfg.decline_slope > 0:
        stop = LANDING if cfg.decline_end is None else min(cfg.decline_end, LANDING)
        t_in = np.clip(np.minimum(day, stop) - cfg.decline_start, 0, None).astype(float)
        if cfg.decline_end is None:
            resid = np.exp(-tp / 40.0) * (day >= LANDING)
            shape = np.where(day < LANDING, t_in, t_in[LANDING - 1] * resid)
        else:
            shape = t_in                                   # plateau: level held, no recovery
        for dd in cfg.decline_domains:
            drift[:, :, dd] = -cfg.decline_slope * shape[None, :]
    # injected events (A4 step gain, A6 PR spike, A7 illness); no random draws, zero when off
    event = np.zeros((N, N_DAYS, D)); ill_daily = np.zeros((N, N_DAYS), dtype=bool)
    if cfg.step_gain:
        d0, amt = cfg.step_gain
        event[:, d0:, 0] += amt
    if cfg.pr_spike:
        d0, dur, amt = cfg.pr_spike
        event[:, d0:d0 + dur, 0] += amt
    if cfg.illness:
        d0, dur, amt, tau = cfg.illness
        ill = np.arange(N) < N // 2
        ramp = np.clip((day - d0 + 1) / 3.0, 0, 1) * ((day >= d0) & (day < d0 + dur))
        rec = np.exp(-np.clip(day - (d0 + dur), 0, None) / tau) * (day >= d0 + dur)
        prof = -(ramp + rec)
        event[ill] += amt * person_amp[ill, :, None] * prof[None, :, None]
        ill_daily[ill, d0:d0 + dur] = True
    base_b = np.broadcast_to(base, (N, N_DAYS, D))
    x_daily = base_b + adapt + drift + event + expl + ar

    # ---- sessions ----
    sd = _session_days(cfg); T = len(sd)
    phase_of_day = np.concatenate([[i] * n for i, n in enumerate(PHASE_DAYS)])
    phase = phase_of_day[sd]
    n_sess = np.arange(T)
    pick = lambda a: a[:, sd]
    x = pick(x_daily)
    parts = {"base": pick(base_b), "adapt": pick(adapt), "drift": pick(drift),
             "event": pick(event), "expl": pick(expl), "ar": pick(ar)}
    e_lag_s = pick(e_lag)

    # ---- observations ----
    rng = rngO
    lam = np.array(FEATURE_LOADING); dom = np.array(FEATURE_DOMAIN)
    y_state = lam[None, None, :] * x[:, :, dom]                            # [N,T,K]
    prac = np.zeros((T, K))
    for k in range(K):
        if FEATURE_PRACTICE[k]:
            prac[:, k] = cfg.practice_amp * (1 - np.exp(-n_sess / cfg.practice_tau))
    load_shift = np.zeros((N, T, K))
    for k in range(K):
        if FEATURE_LOAD_MEAS[k]:
            load_shift[:, :, k] = -cfg.load_on_meas * e_lag_s[:, :, 4] * (mult[:, None] if cfg.body_size else 1.0)
    y_clean = y_state + prac[None] + load_shift
    se = np.full((N, T, K), np.nan)
    mult = np.exp(0.3 * rng.standard_normal((N, T)))
    if cfg.thr_regimes:
        mult = mult * np.where(rng.random((N, T)) < 0.5, 3.0, 1.0)
    se[:, :, THRESHOLD_FEATURE] = cfg.thr_se * mult
    noise = cfg.obs_sd * rng.standard_t(4, size=(N, T, K)) / np.sqrt(2.0)
    noise[:, :, THRESHOLD_FEATURE] = se[:, :, THRESHOLD_FEATURE] * rng.standard_normal((N, T))
    y_full = y_clean + noise

    # ---- missingness and delay ----
    rng = rngM
    miss = rng.random((N, T, K)) < cfg.p_random
    if cfg.burst_rate > 0:
        for a in range(N):
            t = 0
            while t < T:
                if rng.random() < cfg.burst_rate:
                    L = int(rng.integers(3, 11)); miss[a, t:t + L, 3:] = True; t += L
                else:
                    t += 1
    if cfg.p_informative > 0:
        z = (x - x.mean(axis=1, keepdims=True)) / (x.std(axis=1, keepdims=True) + 1e-9)   # [N,T,D]
        logit0 = np.log(cfg.p_informative / (1 - cfg.p_informative))
        p = 1 / (1 + np.exp(-(logit0 - cfg.informative_k * z[:, :, dom])))
        miss |= rng.random((N, T, K)) < p
    arrival = np.broadcast_to(sd[None, :, None], (N, T, K)).astype(float).copy()
    if cfg.delay_mean > 0:
        arrival[:, :, 3:] += np.round(rng.exponential(cfg.delay_mean, (N, T, K - 3)))
    y_obs = np.where(miss, np.nan, y_full)

    truth = {"launch_day": LAUNCH, "landing_day": LANDING, "n_days": N_DAYS,
             "decline_start": cfg.decline_start if cfg.decline_slope > 0 else None,
             "forced_co2": cfg.forced_co2, "load_spike": cfg.load_spike,
             "step_gain": cfg.step_gain, "pr_spike": cfg.pr_spike, "illness": cfg.illness,
             "decline_end": cfg.decline_end,
             "phases": PHASES, "SYNTHETIC": True}
    return SimData(cfg, seed, sd, phase, n_sess, x, parts, pick(expl_j),
                   e, e_lag_s, prac, load_shift, y_clean, y_obs, miss, se, arrival, truth,
                   illness_flag=pick(ill_daily), body=body)
