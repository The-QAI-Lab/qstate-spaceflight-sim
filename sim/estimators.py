"""P06 baseline estimators (S2). ALL OUTPUT IS SYNTHETIC.

E0a / E0b: Q-AIM v1.0 as written in the Q-STATE v2 preprint, Table 4 (pp. 1-16 read):
    z = (f - mu) / (sigma + eps);  S = 100 * sigmoid(b + sum_k w_k * r_k * z_k);  C = sum(|w| q I) / sum|w|
    mu_{t+1} = alpha * f + (1 - alpha) * mu_t
The preprint does not state (as read): default w, b, alpha, eps; how sigma is estimated; how a missing
feature enters S; or the decision policy pi. Implementation choices below are ASSUMPTIONS:
    - sigma^2 is an EWMA of squared deviations with the same alpha (init from first n_init readings)
    - r_k = +1 (all generator features are higher-is-better); b = 0; q = 1 for an observed reading
    - E0a: missing features dropped and weights renormalized; E0b: missing feature contributes z = 0
    - a reading that arrives after its session day counts as missing for that session (no backfill)
    - the baseline is not updated when a feature is missing
E4 persistence and E5 per-phase mean use a FROZEN preflight reference and are causal.
`proxy_alert` is a SIMULATION PROXY, not the lab's pi.
"""
import numpy as np
from config import FEATURE_DOMAIN


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def score_stream(f, avail, w, *, alpha=0.1, eps=1e-6, n_init=4, b=0.0, missing_rule="renorm"):
    """v1.0 for one person and one domain. f, avail: [T,K]. Returns dict of [T] arrays (and traces)."""
    T, K = f.shape
    w = np.asarray(w, float)
    mu = np.full(K, np.nan); var = np.full(K, np.nan)
    buf = [[] for _ in range(K)]; ready = np.zeros(K, bool)
    zbar = np.full(T, np.nan); C = np.zeros(T)
    mu_tr = np.full((T, K), np.nan); sd_tr = np.full((T, K), np.nan)
    for t in range(T):
        z = np.zeros(K); use = np.zeros(K, bool)
        mu_tr[t] = mu; sd_tr[t] = np.sqrt(var)
        for k in range(K):
            if not avail[t, k]:
                continue
            if ready[k]:
                z[k] = (f[t, k] - mu[k]) / (np.sqrt(var[k]) + eps); use[k] = True
            else:
                buf[k].append(f[t, k])
                if len(buf[k]) >= n_init:
                    mu[k] = np.mean(buf[k]); var[k] = np.var(buf[k], ddof=1); ready[k] = True
        if use.any():
            if missing_rule == "renorm":
                zbar[t] = w.sum() * (w[use] @ z[use]) / w[use].sum()
            elif missing_rule == "zero":
                zbar[t] = w[use] @ z[use]            # missing contributes z = 0 (reads as normal)
            else:
                raise ValueError(missing_rule)
        C[t] = np.abs(w[use]).sum() / np.abs(w).sum()
        for k in np.flatnonzero(use):                 # update only features observed this session
            d = f[t, k] - mu[k]
            var[k] = alpha * d * d + (1 - alpha) * var[k]
            mu[k] = alpha * f[t, k] + (1 - alpha) * mu[k]
    return {"zbar": zbar, "S": 100 * sigmoid(b + zbar), "C": C, "mu": mu_tr, "sigma": sd_tr}


def available(sim):
    """Readings usable at their own session: observed and arrived by the session day."""
    return (~sim.missing) & (sim.arrival_day <= sim.session_day[None, :, None])


def _domain_features(n_dom=2):
    return [np.flatnonzero(np.array(FEATURE_DOMAIN) == d) for d in range(n_dom)]


def run_v1(sim, missing_rule="renorm", weights=None, **kw):
    """E0a (renorm) / E0b (zero). weights: list per domain of weight vectors (default equal, sum 1)."""
    N, T, K = sim.y.shape
    doms = _domain_features(); av = available(sim)
    out = {k: np.full((N, T, 2), np.nan) for k in ("zbar", "S", "C")}
    for a in range(N):
        for d, idx in enumerate(doms):
            w = np.full(len(idx), 1.0 / len(idx)) if weights is None else np.asarray(weights[d])
            r = score_stream(sim.y[a][:, idx], av[a][:, idx], w, missing_rule=missing_rule, **kw)
            for key in out:
                out[key][a, :, d] = r[key]
    return out


def _frozen_index(sim, eps=1e-6):
    """Per-feature z against a frozen preflight reference (phase 0 only; NaN during preflight)."""
    N, T, K = sim.y.shape; av = available(sim)
    z = np.full((N, T, K), np.nan); pre = sim.phase == 0
    for a in range(N):
        for k in range(K):
            v = sim.y[a][pre & av[a][:, k], k]
            if len(v) < 2:
                continue
            m, s = v.mean(), v.std(ddof=1)
            ok = (~pre) & av[a][:, k]
            z[a, ok, k] = (sim.y[a, ok, k] - m) / (s + eps)
    return z


def run_frozen(sim, kind):
    """E4 persistence ('persist') and E5 per-phase mean ('phase_mean') on the frozen-reference index."""
    z = _frozen_index(sim); N, T, K = z.shape
    zbar = np.full((N, T, 2), np.nan); C = np.zeros((N, T, 2))
    for d, idx in enumerate(_domain_features()):
        have = ~np.isnan(z[:, :, idx])
        raw = np.where(have, z[:, :, idx], 0.0).sum(-1) / np.maximum(have.sum(-1), 1)
        raw[~have.any(-1)] = np.nan
        C[:, :, d] = have.sum(-1) / len(idx)
        for a in range(N):
            last = np.nan
            for t in range(T):
                if not np.isnan(raw[a, t]):
                    last = raw[a, t]
                if kind == "persist":
                    zbar[a, t, d] = last
                elif kind == "phase_mean":
                    same = (sim.phase[:t + 1] == sim.phase[t]) & ~np.isnan(raw[a, :t + 1])
                    zbar[a, t, d] = raw[a, :t + 1][same].mean() if same.any() else np.nan
                else:
                    raise ValueError(kind)
    return {"zbar": zbar, "S": 100 * sigmoid(zbar), "C": C}


def proxy_alert(S, C, cutoff=40.0, c_min=0.5):
    """SIMULATION PROXY for pi (preprint defers thresholds). Alert = Retest (no estimate or low
    confidence) or S below cutoff (Monitor/Modify/Refer-like). Cutoffs are swept {30, 40, 50}."""
    return np.isnan(S) | (C < c_min) | (S < cutoff)
