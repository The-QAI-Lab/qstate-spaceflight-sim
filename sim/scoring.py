"""P06 scoring harness (Amendments 3, 4, 5). ALL OUTPUT IS SYNTHETIC. Uses generator ground truth only.

Matched truths, in the person's own spread units (s = sample SD of the person's latent AR component):
  truth_ref   = (x - base) / s                         matched to z_ref
  truth_phase = (x - base - adapt) / s                 matched to z_phase (state minus baseline plus expected adaptation)
  truth_adapt = (x_t - mean(x over the previous W sessions)) / s   matched to z_adapt (W = 10, parameters_fixed.md)
  truth_phase_adj = (x - base - adapt - expl) / s      DIAGNOSTIC for exposure-conditioned estimators (rungs B, C), which
                                                       remove the exposure-explained shift; reported separately
Scale-free metrics are the backbone (pooled and mean within-person correlation). Standardized RMSE is secondary,
after ONE scale factor per estimator and deviation type, calibrated on development seeds only (slope through origin).
Detection and false-alert metrics follow Amendment 3: Escalate-only headline, Notes and Monitors per person-month,
delay to first Monitor and first Escalate, missed = never reaches Escalate from true-decline onset to the end.
True decline onset = first session where the generator's drift component is below -3 units (approved 2026-12-16).
Person-months count sessions from launch on (phase > 0) at the session cadence / 30 days.
"""
import numpy as np
import tiers as T

W_RECENT = 10
DECLINE_THRESHOLD = -3.0


def spread(sim):
    return np.std(sim.x_parts["ar"], axis=1, ddof=1)[:, None, :]           # [N,1,D]


def truths(sim, window=W_RECENT):
    p = sim.x_parts; s = spread(sim)
    out = {"ref": (sim.x - p["base"]) / s,
           "phase": (sim.x - p["base"] - p["adapt"]) / s,
           "phase_adj": (sim.x - p["base"] - p["adapt"] - p["expl"]) / s}
    N, Tn, D = sim.x.shape
    ta = np.full((N, Tn, D), np.nan)
    for t in range(3, Tn):
        lo = max(0, t - window)
        ta[:, t] = (sim.x[:, t] - sim.x[:, lo:t].mean(axis=1)) / s[:, 0]
    out["adapt"] = ta
    return out


def _pairs(e, t):
    m = np.isfinite(e) & np.isfinite(t)
    return e[m], t[m], m


def pooled_corr(e, t, min_pairs=20):
    a, b, _ = _pairs(e, t)
    if len(a) < min_pairs or a.std() == 0 or b.std() == 0:
        return np.nan
    return float(np.corrcoef(a, b)[0, 1])


def within_person_corr(e, t, min_pairs=10):
    """Mean over persons and domains of the within-person correlation."""
    vals = []
    for a in range(e.shape[0]):
        for d in range(e.shape[2]):
            x, y, _ = _pairs(e[a, :, d], t[a, :, d])
            if len(x) >= min_pairs and x.std() > 0 and y.std() > 0:
                vals.append(np.corrcoef(x, y)[0, 1])
    return float(np.mean(vals)) if vals else np.nan


def scale_factor(es, ts):
    """Slope through the origin of truth on estimate, pooled over lists of arrays (development seeds only)."""
    num = den = 0.0
    for e, t in zip(es, ts):
        a, b, _ = _pairs(e, t)
        num += float(a @ b); den += float(a @ a)
    return num / den if den > 0 else np.nan


def scaled_rmse(e, t, b):
    a, c, _ = _pairs(e, t)
    return float(np.sqrt(np.mean((b * a - c) ** 2))) if len(a) else np.nan


def decline_onset(sim, threshold=DECLINE_THRESHOLD):
    """First session index per person where drift < threshold in any domain; -1 if none."""
    low = (sim.x_parts["drift"] < threshold).any(axis=2)
    return np.where(low.any(axis=1), low.argmax(axis=1), -1)


def episodes_rate(tier, sim, level, mask=None, window=None):
    """Episodes (rising edges of tier >= level) per person-month over sessions in `window` (default phase > 0)."""
    w = (sim.phase > 0) if window is None else window
    tt = np.where(w[None, :], tier, 0)
    if mask is not None:
        tt = np.where(mask, 0, tt)
    cadence = float(np.median(np.diff(sim.session_day)))
    months = w.sum() * cadence / 30.0
    return float(T.episodes(tt, level).sum() / (tier.shape[0] * months))


def detection(sim, tier, level):
    """Detection of true decline: per person with an onset, the first session >= onset with tier >= level.
    Returns (n_with_decline, n_detected, delays_in_days list)."""
    on = decline_onset(sim); n = n_det = 0; delays = []
    for a in range(tier.shape[0]):
        if on[a] < 0:
            continue
        n += 1
        hit = np.flatnonzero(tier[a, on[a]:] >= level)
        if len(hit):
            n_det += 1; delays.append(float(sim.session_day[on[a] + hit[0]] - sim.session_day[on[a]]))
    return n, n_det, delays


def paired_summary(diffs, n_boot=2000, seed=0):
    """Mean paired difference across seeds with a 95% bootstrap interval over seeds."""
    d = np.asarray([x for x in diffs if np.isfinite(x)], float)
    if len(d) == 0:
        return {"mean": np.nan, "lo": np.nan, "hi": np.nan, "n": 0}
    rng = np.random.default_rng(seed)
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(n_boot)])
    return {"mean": float(d.mean()), "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5)), "n": int(len(d))}
