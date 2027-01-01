"""Q-AIM v1.1 (qaim_v1_1_definition.md v0.2; F1-F7 confirmed, D16). ALL OUTPUT IS SYNTHETIC.

v1.0 architecture (adaptive baseline, z, additive weighted fusion, sigmoid, completeness) plus fixes F1-F7,
each toggleable. F8 (decision policy) is the shared rule in tiers.py. Same S2 assumptions as v1.0: equal
weights summing to 1, r = +1, b = 0, q = 1; baseline not updated when a feature is missing.
  F1 drop missing features, renormalize; withhold the score when available weight < MIN_WEIGHT.
  F2 spread floor sigma_eff = max(sigma_hat, FLOOR_FRAC * sigma_0), sigma_0 = spread of the init readings.
  F3 the deviation used for updating mu and sigma^2 is Winsorized at +-C * sigma_eff; the raw z is still scored.
  F4 update weight alpha_n = max(alpha, 1/n), n = readings absorbed including the new one.
  F5 no score until N_INIT readings per feature; `immature` flag while any feature is not ready.
  F6 a reading that arrives after its session day is not in the as-of score; `zbar_rev` is the labeled revision
     including late readings, scored against the baseline as it stood at that session. Late readings do not
     update the baseline (assumption).
  F7 confidence components reported separately: completeness, quality, recency. In this simulation quality = 1
     for every observed reading (no use of SE, that is v2.0) and recency = 1 (no carry-forward), so only
     completeness varies; they are kept as fields for the record.
All parameter values are placeholders (v1.1 definition); none is tuned on evaluation seeds.
"""
import numpy as np
from estimators import sigmoid, available, _domain_features

ALPHA, EPS, N_INIT = 0.1, 1e-6, 4
CLIP_C, FLOOR_FRAC, MIN_WEIGHT = 3.0, 0.5, 0.5
ALL_ON = {"f1": True, "f2": True, "f3": True, "f4": True}


def score_stream_v11(f, avail, avail_rev, w, *, alpha=ALPHA, eps=EPS, n_init=N_INIT, c=CLIP_C,
                     floor_frac=FLOOR_FRAC, min_weight=MIN_WEIGHT, toggles=None):
    tg = dict(ALL_ON, **(toggles or {}))
    T, K = f.shape; w = np.asarray(w, float)
    mu = np.full(K, np.nan); var = np.full(K, np.nan); sd0 = np.full(K, np.nan)
    n = np.zeros(K, int); buf = [[] for _ in range(K)]; ready = np.zeros(K, bool)
    o = {k: np.full(T, np.nan) for k in ("zbar", "zbar_rev", "S", "completeness", "quality", "recency")}
    o["immature"] = np.zeros(T, bool); o["withheld"] = np.zeros(T, bool)
    zraw = np.full((T, K), np.nan)
    for t in range(T):
        o["immature"][t] = not ready.all()
        z = np.zeros(K); use = np.zeros(K, bool); zr = np.zeros(K); use_rev = np.zeros(K, bool)
        for k in range(K):
            if avail[t, k]:
                if ready[k]:
                    s_eff = max(np.sqrt(var[k]), floor_frac * sd0[k]) if tg["f2"] else np.sqrt(var[k])
                    z[k] = (f[t, k] - mu[k]) / (s_eff + eps); zraw[t, k] = z[k]; use[k] = True
                else:
                    buf[k].append(f[t, k])
                    if len(buf[k]) >= n_init:
                        mu[k] = np.mean(buf[k]); var[k] = np.var(buf[k], ddof=1)
                        sd0[k] = np.sqrt(var[k]); n[k] = n_init; ready[k] = True
            elif avail_rev[t, k] and ready[k]:               # late reading: revision only
                s_eff = max(np.sqrt(var[k]), floor_frac * sd0[k]) if tg["f2"] else np.sqrt(var[k])
                zr[k] = (f[t, k] - mu[k]) / (s_eff + eps); use_rev[k] = True
        wa = np.abs(w)
        frac = wa[use].sum() / wa.sum()
        o["completeness"][t] = frac; o["quality"][t] = 1.0 if use.any() else np.nan
        o["recency"][t] = 1.0 if use.any() else np.nan
        ok = use.any() and (frac >= min_weight if tg["f1"] else True)
        if ok:
            o["zbar"][t] = w.sum() * (w[use] @ z[use]) / w[use].sum()
        else:
            o["withheld"][t] = True
        ur = use | use_rev; zz = np.where(use, z, zr); frac_r = wa[ur].sum() / wa.sum()
        if ur.any() and (frac_r >= min_weight if tg["f1"] else True):
            o["zbar_rev"][t] = w.sum() * (w[ur] @ zz[ur]) / w[ur].sum()
        for k in np.flatnonzero(use):
            s_eff = max(np.sqrt(var[k]), floor_frac * sd0[k]) if tg["f2"] else np.sqrt(var[k])
            d = f[t, k] - mu[k]
            if tg["f3"]:
                d = float(np.clip(d, -c * s_eff, c * s_eff))
            n[k] += 1
            a = max(alpha, 1.0 / n[k]) if tg["f4"] else alpha
            var[k] = (1 - a) * var[k] + a * d * d
            mu[k] = mu[k] + a * d
    o["S"] = 100 * sigmoid(o["zbar"])
    o["z_feat"] = zraw
    return o


def run_v11(sim, toggles=None, weights=None, **kw):
    """Arrays [N,T,2] for zbar, zbar_rev, S, completeness, immature, withheld."""
    N, T, K = sim.y.shape
    doms = _domain_features(); av = available(sim); rev = ~sim.missing
    keys = ("zbar", "zbar_rev", "S", "completeness", "quality", "recency")
    out = {k: np.full((N, T, 2), np.nan) for k in keys}
    out["immature"] = np.zeros((N, T, 2), bool); out["withheld"] = np.zeros((N, T, 2), bool)
    for a in range(N):
        for d, idx in enumerate(doms):
            w = np.full(len(idx), 1.0 / len(idx)) if weights is None else np.asarray(weights[d])
            r = score_stream_v11(sim.y[a][:, idx], av[a][:, idx], rev[a][:, idx], w, toggles=toggles, **kw)
            for k in out:
                out[k][a, :, d] = r[k]
    return out
