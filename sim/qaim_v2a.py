"""Q-AIM v2.0 rung A (qaim_v2_0_definition.md). ALL OUTPUT IS SYNTHETIC.

Frozen preflight anchor, phase offsets with shrinkage, hierarchical spread, z_ref / z_phase / z_adapt, F1-style
composite (drop missing, renormalize, withhold below MIN_WEIGHT), staged unlock cap (D12). Causal.
  anchor[k]   = mean of the person's available preflight (phase 0) readings; frozen at launch.
  sigma^2[k]  = (NU0 * sigma0[k]^2 + (n-1) * s^2) / (NU0 + n - 1)     (shrinkage to the dev-seed prior)
  z_ref       = (y - anchor) / sigma
  delta       = (KAPPA * delta_prior[k,phase] + n_phi * mean_phi(z_ref)) / (KAPPA + n_phi)   (person offset, z units)
  z_phase     = z_ref - delta                                           (offset BEFORE absorbing this reading)
Person offsets are updated only from scored in-flight readings; a reported-illness flag freezes the update for
at most MAX_FREEZE consecutive sessions (parameters_fixed.md). Preflight sessions are not scored (NaN).
Maturity (D12): a feature is mature when it has >= N_MATURE preflight readings (simplification of "stable
spread"); domain cap = 3 if all features mature, 2 if >= 2/3, else 1 (Note only). Assumptions for confirmation:
NU0 = 4, KAPPA = 10, N_MATURE = 8, offsets from the benign dev-seed prior (priors_dev.json).
Rung A has no exposure model, no state filter, and no practice correction (rungs B, C).
"""
import json, os
import numpy as np
from config import FEATURE_DOMAIN
from estimators import available, _domain_features
from qaim_v11 import run_v11

NU0, KAPPA, N_MATURE, MIN_WEIGHT, MAX_FREEZE, EPS = 4.0, 10.0, 8, 0.5, 5, 1e-6
PRIORS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "priors_dev.json")


def load_priors(path=PRIORS_PATH):
    with open(path) as fh:
        p = json.load(fh)
    assert p["SYNTHETIC"] and "1000-1049" in p["source"]
    out = {"sigma0": np.array(p["sigma0"]), "delta": np.array(p["delta"])}
    for key in ("g_mean_c5", "g_sd_c5", "g_mean_lag0", "g_sd_lag0", "R_z", "Q_domain", "P0_domain", "practice_curve", "rho_session"):
        if key in p:
            out[key] = np.array(p[key])
    return out


def anchors(sim, av, pr, nu0=NU0):
    """Frozen preflight anchor and hierarchical sigma per person and feature. Returns anchor, sig, n_pre [N,K]."""
    N, T, K = sim.y.shape; pre = sim.phase == 0
    anchor = np.full((N, K), np.nan); sig = np.full((N, K), np.nan); n_pre = np.zeros((N, K), int)
    for a in range(N):
        for k in range(K):
            v = sim.y[a][pre & av[a][:, k], k]; n = len(v); n_pre[a, k] = n
            if n >= 1:
                anchor[a, k] = v.mean()
                s2 = v.var(ddof=1) if n >= 2 else 0.0
                sig[a, k] = np.sqrt((nu0 * pr["sigma0"][k] ** 2 + (n - 1) * s2) / (nu0 + n - 1))
    return anchor, sig, n_pre


def _composite(z, use, min_weight):
    frac = use.mean()
    if use.any() and frac >= min_weight:
        return float(z[use].mean()), frac
    return np.nan, frac


def run_v2a(sim, priors=None, flag=None, kappa=KAPPA, nu0=NU0, n_mature=N_MATURE, min_weight=MIN_WEIGHT,
            person_offsets=True, cap=True):
    pr = priors if priors is not None else load_priors()
    N, T, K = sim.y.shape; doms = _domain_features(); av = available(sim)
    pre = sim.phase == 0
    z_ref = np.full((N, T, 2), np.nan); z_ph = np.full((N, T, 2), np.nan)
    comp = np.full((N, T, 2), np.nan); withheld = np.zeros((N, T, 2), bool)
    capv = np.full((N, 2), 3, int); n_pre = np.zeros((N, K), int)
    P = pr["delta"].shape[1]
    anchor_all, sig_all, n_pre = anchors(sim, av, pr, nu0)
    for a in range(N):
        anchor, sig = anchor_all[a], sig_all[a]
        n_ph = np.zeros((K, P)); m_ph = np.zeros((K, P)); frz = 0
        for d, idx in enumerate(doms):
            nm = int((n_pre[a, idx] >= n_mature).sum())
            capv[a, d] = 3 if nm == len(idx) else (2 if nm * 3 >= 2 * len(idx) else 1)
        for t in range(T):
            p = int(sim.phase[t])
            if p == 0:
                continue
            frozen = False
            if flag is not None and flag[a, t]:
                frz += 1; frozen = frz <= MAX_FREEZE
            else:
                frz = 0
            zr = np.full(K, np.nan); zp = np.full(K, np.nan)
            for k in range(K):
                if av[a, t, k] and not np.isnan(anchor[k]):
                    zr[k] = (sim.y[a, t, k] - anchor[k]) / (sig[k] + EPS)
                    dl = pr["delta"][k, p]
                    if person_offsets:
                        dl = (kappa * dl + n_ph[k, p] * (m_ph[k, p])) / (kappa + n_ph[k, p])
                    zp[k] = zr[k] - dl
            for d, idx in enumerate(doms):
                use = ~np.isnan(zr[idx])
                a_, frac = _composite(zr[idx], use, min_weight)
                b_, _ = _composite(zp[idx], use, min_weight)
                z_ref[a, t, d] = a_; z_ph[a, t, d] = b_; comp[a, t, d] = frac
                withheld[a, t, d] = np.isnan(a_)
            if person_offsets and not frozen:
                for k in range(K):
                    if not np.isnan(zr[k]):
                        n_ph[k, p] += 1; m_ph[k, p] += (zr[k] - m_ph[k, p]) / n_ph[k, p]
    z_adapt = run_v11(sim)["zbar"]
    return {"z_ref": z_ref, "z_phase": z_ph, "z_adapt": z_adapt, "completeness": comp, "withheld": withheld,
            "cap": capv if cap else np.full((N, 2), 3, int), "n_pre": n_pre}
