"""Q-AIM v2.0 rung C (headline): rung B + local-level state-space filter per domain (Level C, C3, C7). SYNTHETIC.

Runs on the per-feature residual inputs exported by rung B (so beta, phase offsets, anchors and C1/C5 are exactly
rung B's). Per domain, a scalar latent state x (z units: deviation from the phase-expected, exposure-adjusted
level), random walk with process noise Q:   x_t = x_{t-1} + w,   r_k = x_t + v_k,   v_k ~ N(0, R_k).
    r_k = z_ref_k - beta_k . gc - delta_k - [C3] (c_k(n_t) - mean_pre c_k)
  C3: population learning curve c_k(n) (frozen dev-seed prior from a practice-only development cohort, relative to
      plateau); removes the practice drift a short preflight anchor leaves in the readings, relative to the 20-session
      convention of the frozen phase-offset prior (see practice_correction). (The plateau-freeze rule of C3 belongs to the adaptive baseline, which
      rung C does not use, so it is not implemented here.)
  C7: for the threshold feature R_k,t = max(R_k, (se_t / sigma_k)^2).
Missing features skip their update; the posterior variance P grows by Q at every session, so intervals widen and the
point estimate never moves toward normal. Innovations are clipped at +-CLIP*sqrt(S) (robust to heavy tails). A
reported-illness flag freezes the update for at most MAX_FREEZE sessions (parameters_fixed.md).
Posterior-based confidence: sd_total^2 = P + anchor variance (mean 1/n_pre over the domain's features);
confidence = 1 / (1 + sd_total) (monotone in sd_total; observability is the `updated` flag).
This REPLACES the maturity cap (D12): tier inputs are the conservative indices d = x + CRED * sd_total (+ delta for the
anchor-referenced one), so an immature anchor widens sd_total instead of hard-capping the tier.
Innovation drift flag: CUSUM on the mean standardized adverse innovation; feeds Monitor ("the model no longer fits this
person"); it never re-baselines.
Assumptions to confirm: CLIP = 3, CRED = 1, drift allowance 0.5 and threshold = tiers.H, R / Q / P0 / curve from the
frozen development-seed priors (priors_dev.json), random-walk state (no mean reversion), equal domain composite.
"""
import numpy as np
from config import THRESHOLD_FEATURE
from estimators import available, _domain_features
from qaim_v2a import load_priors, MAX_FREEZE
from qaim_v2b import run_v2b
import tiers as T

CLIP = 3.0
CRED = 1.0
DRIFT_ALLOW = 0.5


def kf_step(x, P, r, R, clip=CLIP):
    """One scalar measurement update. Returns posterior mean, variance and the unclipped standardized innovation."""
    S = P + R
    nu = r - x
    nuc = float(np.clip(nu, -clip * np.sqrt(S), clip * np.sqrt(S)))
    K = P / S
    return x + K * nuc, (1.0 - K) * P, nu / np.sqrt(S)


def practice_correction(curve, n_t, pre_idx):
    """Practice shift of this reading relative to the convention baked into the frozen phase-offset prior, which was
    built from 20-session preflights: c(n_t) - mean_pre(c) + mean(curve). Zero for a 20-session preflight read at
    plateau; positive when a short preflight anchored the person while practice was still rising."""
    c = lambda n: curve[n] if n < len(curve) else 0.0
    if len(pre_idx) == 0:
        return 0.0
    return c(n_t) - float(np.mean([c(int(n)) for n in pre_idx])) + float(np.mean(curve))


def kf_loglik(U, avail, R, Q, P0, clip=CLIP):
    """Gaussian log-likelihood of sequential innovations for one person/domain. U, avail: [T,K]; R: [K]."""
    x, P, ll = 0.0, P0, 0.0
    for t in range(U.shape[0]):
        P += Q
        for k in range(U.shape[1]):
            if avail[t, k]:
                S = P + R[k]; nu = U[t, k] - x
                ll += -0.5 * (np.log(2 * np.pi * S) + nu * nu / S)
                x, P, _ = kf_step(x, P, U[t, k], R[k], clip)
    return ll


def drift_cusum(e, allow=DRIFT_ALLOW):
    """One-sided CUSUM on adverse (negative) standardized innovations; NaN pauses accumulation."""
    c = 0.0; out = np.zeros(len(e))
    for t, x in enumerate(e):
        if not np.isnan(x):
            c = max(0.0, c + (-x) - allow)
        out[t] = c
    return out


def run_v2c(sim, priors=None, flag=None, toggles=None, cred=CRED, clip=CLIP, h_drift=None, **kw):
    tg = dict({"c3": True, "c7": True}, **(toggles or {}))
    pr = priors if priors is not None else load_priors()
    hd = T.H if h_drift is None else h_drift
    ob = run_v2b(sim, priors=pr, flag=flag, toggles={k: v for k, v in tg.items() if k in ("b", "c5", "c1")}, **kw)
    N, Tn, K = sim.y.shape; doms = _domain_features(); av = available(sim)
    Q = pr["Q_domain"]; P0 = pr["P0_domain"]; R0 = pr["R_z"]; curve = pr["practice_curve"]
    shape = (N, Tn, 2)
    x = np.full(shape, np.nan); Pp = np.full(shape, np.nan); sd = np.full(shape, np.nan)
    updated = np.zeros(shape, bool); dref = np.full(shape, np.nan); dph = np.full(shape, np.nan)
    zref = np.full(shape, np.nan); zph = np.full(shape, np.nan); inn = np.full(shape, np.nan)
    drift = np.zeros(shape); dflag = np.zeros(shape, bool)
    first = int(np.flatnonzero(sim.phase > 0)[0])
    for a in range(N):
        pre_idx = [np.flatnonzero((sim.phase == 0) & av[a][:, k]) for k in range(K)]
        for d, idx in enumerate(doms):
            xs, P, frz = 0.0, P0[d], 0
            var_anchor = float(np.mean([1.0 / max(len(pre_idx[k]), 1) for k in idx]))
            for t in range(first, Tn):
                P += Q[d]
                frozen = False
                if flag is not None and flag[a, t]:
                    frz += 1; frozen = frz <= MAX_FREEZE
                else:
                    frz = 0
                zs = []; dls = []
                if not frozen:
                    for k in idx:
                        zr = ob["zr_k"][a, t, k]
                        if np.isnan(zr):
                            continue
                        r = zr - ob["ex_k"][a, t, k] - ob["dl_k"][a, t, k]
                        if tg["c3"]:
                            r -= practice_correction(curve[k], int(sim.n_session[t]), pre_idx[k])
                        R = R0[k]
                        if tg["c7"] and k == THRESHOLD_FEATURE and not np.isnan(sim.se[a, t, k]):
                            R = max(R, (sim.se[a, t, k] / ob["sig"][a, k]) ** 2)
                        xs, P, zi = kf_step(xs, P, r, R, clip)
                        zs.append(zi); dls.append(ob["dl_k"][a, t, k])
                x[a, t, d] = xs; Pp[a, t, d] = P
                sd[a, t, d] = np.sqrt(P + var_anchor)
                if zs:
                    updated[a, t, d] = True
                    dl = float(np.mean(dls)); zph[a, t, d] = xs; zref[a, t, d] = xs + dl
                    dph[a, t, d] = xs + cred * sd[a, t, d]; dref[a, t, d] = xs + dl + cred * sd[a, t, d]
                    inn[a, t, d] = float(np.mean(zs))
            drift[a, :, d] = drift_cusum(inn[a, :, d]); dflag[a, :, d] = drift[a, :, d] > hd
    return {"x": x, "P": Pp, "sd": sd, "confidence": 1.0 / (1.0 + sd), "updated": updated,
            "z_ref": zref, "z_phase": zph, "d_ref": dref, "d_phase": dph, "innovation": inn,
            "drift_cusum": drift, "drift_flag": dflag, "z_adapt": ob["z_adapt"], "explained": ob["explained"],
            "explained_load": ob["explained_load"], "n_pre": ob["n_pre"], "cap": np.full((N, 2), 3, int),
            "beta": ob["beta"]}


def tiers_c(out, flag=None, h=None, **kw):
    """Shared dual tier rule on the conservative indices; cap replaced by posterior width; the drift flag (CUSUM > h,
    the same h as the cumulative detector) feeds Monitor."""
    hh = T.H if h is None else h
    return T.tiers_dual_person(out["d_ref"], out["d_phase"], flag=flag, cap=None,
                               monitor_flag=out["drift_cusum"] > hh, h=hh, **kw)
