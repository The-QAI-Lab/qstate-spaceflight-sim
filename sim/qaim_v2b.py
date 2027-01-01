"""Q-AIM v2.0 rung B: rung A + exposure conditioning (Level B, C1, C5). ALL OUTPUT IS SYNTHETIC.

Exposure features g[a,t,j]: causal exponential lag of the observed daily exposure (half-life HL days, prior
median, C5), minus the person's preflight mean of the lagged exposure. The estimator sees exposures without
error (assumption) and does not know the generator's kernels or effect sizes (gamma kernels, tanh effects).
Centred, standardized exposure: gc = (g - g_mean[j, phase]) / g_sd[j], with g_mean, g_sd from the frozen
development-seed priors (priors_dev.json), so beta explains excursions relative to the typical phase exposure.
Per feature k, beta[k] is a crew-pooled ridge regression (zero-mean prior, RIDGE) of
    r = z_ref - delta_prior[k, phase]   on   gc,
fit causally: session t uses only sessions before t of all crew members; flagged sessions are excluded.
    z_phase = z_ref - delta_person - beta[k] . gc          (explained shift removed; residual scored)
The person offset delta_person is updated from (z_ref - beta . gc). Toggles: b (off = rung A), c5 (off = no lag,
current value), c1 (off = load excluded from g, so load-shifted readings look like state change).
Reported: z_ref, z_phase (residual), explained shift (composite), explained_load (the load part), z_adapt.
Cumulative dose (column 3) is NOT fitted by default (toggle dose): within a phase it is a time trend, so a crew-wide
decline would be learned as a dose effect (identifiability, model_spec section 4); it is kept in g for reporting.
Assumptions to confirm: HL = 2 days, RIDGE = 50, linear effects, pooled beta, equal weights in the composite.
"""
import numpy as np
from estimators import available, _domain_features
from qaim_v11 import run_v11
from qaim_v2a import (load_priors, anchors, _composite, NU0, KAPPA, N_MATURE, MIN_WEIGHT, MAX_FREEZE, EPS)

HL = 2.0
RIDGE = 50.0
J_LOAD = 4
J_DOSE = 3


def exposure_features(sim, c5=True, hl=HL):
    """g [N,T,J]: lagged exposure at session days minus the person's preflight mean of the lagged exposure."""
    e = sim.e_daily; N, D, J = e.shape
    if c5:
        lam = 0.5 ** (1.0 / hl); ell = np.zeros_like(e); ell[:, 0] = e[:, 0]
        for d in range(1, D):
            ell[:, d] = lam * ell[:, d - 1] + (1 - lam) * e[:, d]
    else:
        ell = e
    launch = int(sim.session_day[sim.phase > 0][0])
    ref = ell[:, :launch].mean(axis=1, keepdims=True)
    return (ell - ref)[:, sim.session_day, :]


def run_v2b(sim, priors=None, flag=None, toggles=None, kappa=KAPPA, nu0=NU0, n_mature=N_MATURE,
            min_weight=MIN_WEIGHT, ridge=RIDGE, person_offsets=True, cap=True):
    tg = dict({"b": True, "c5": True, "c1": True, "dose": False}, **(toggles or {}))
    pr = priors if priors is not None else load_priors()
    N, T, K = sim.y.shape; doms = _domain_features(); av = available(sim)
    P = pr["delta"].shape[1]
    suffix = "c5" if tg["c5"] else "lag0"
    gmean, gsd = pr["g_mean_" + suffix], pr["g_sd_" + suffix]                     # [J,P], [J]
    J = gmean.shape[0]
    g = exposure_features(sim, c5=tg["c5"])
    cols = np.array([j for j in range(J) if (tg["c1"] or j != J_LOAD) and (tg["dose"] or j != J_DOSE)])
    anchor, sig, n_pre = anchors(sim, av, pr, nu0)
    A = np.stack([ridge * np.eye(J) for _ in range(K)]); bv = np.zeros((K, J))
    z_ref = np.full((N, T, 2), np.nan); z_ph = np.full((N, T, 2), np.nan)
    expl = np.full((N, T, 2), np.nan); expl_load = np.full((N, T, 2), np.nan)
    comp = np.full((N, T, 2), np.nan); withheld = np.zeros((N, T, 2), bool)
    capv = np.full((N, 2), 3, int)
    n_ph = np.zeros((N, K, P)); m_ph = np.zeros((N, K, P)); frz = np.zeros(N, int)
    betas = np.zeros((T, K, J))
    zr_arr = np.full((N, T, K), np.nan); ex_arr = np.full((N, T, K), np.nan); dl_arr = np.full((N, T, K), np.nan)
    for a in range(N):
        for d, idx in enumerate(doms):
            nm = int((n_pre[a, idx] >= n_mature).sum())
            capv[a, d] = 3 if nm == len(idx) else (2 if nm * 3 >= 2 * len(idx) else 1)
    for t in range(T):
        p = int(sim.phase[t])
        if p == 0:
            continue
        beta = np.zeros((K, J))
        if tg["b"]:
            for k in range(K):
                Ak = A[k][np.ix_(cols, cols)]
                beta[k, cols] = np.linalg.solve(Ak, bv[k, cols])
        betas[t] = beta
        acc = []
        for a in range(N):
            frozen = False
            if flag is not None and flag[a, t]:
                frz[a] += 1; frozen = frz[a] <= MAX_FREEZE
            else:
                frz[a] = 0
            gc = (g[a, t] - gmean[:, p]) / gsd
            zr = np.full(K, np.nan); zp = np.full(K, np.nan); ex = np.full(K, np.nan); exl = np.full(K, np.nan)
            for k in range(K):
                if av[a, t, k] and not np.isnan(anchor[a, k]):
                    zr[k] = (sim.y[a, t, k] - anchor[a, k]) / (sig[a, k] + EPS)
                    ex[k] = beta[k] @ gc; exl[k] = beta[k, J_LOAD] * gc[J_LOAD]
                    dl = pr["delta"][k, p]
                    if person_offsets:
                        dl = (kappa * dl + n_ph[a, k, p] * m_ph[a, k, p]) / (kappa + n_ph[a, k, p])
                    zp[k] = zr[k] - ex[k] - dl
                    zr_arr[a, t, k] = zr[k]; ex_arr[a, t, k] = ex[k]; dl_arr[a, t, k] = dl
                    if not (flag is not None and flag[a, t]):
                        acc.append((k, gc, zr[k] - pr["delta"][k, p]))
            for d, idx in enumerate(doms):
                use = ~np.isnan(zr[idx])
                z_ref[a, t, d], comp[a, t, d] = _composite(zr[idx], use, min_weight)
                z_ph[a, t, d], _ = _composite(zp[idx], use, min_weight)
                withheld[a, t, d] = np.isnan(z_ref[a, t, d])
                if use.any():
                    expl[a, t, d] = ex[idx][use].mean(); expl_load[a, t, d] = exl[idx][use].mean()
            if person_offsets and not frozen:
                for k in range(K):
                    if not np.isnan(zr[k]):
                        n_ph[a, k, p] += 1; m_ph[a, k, p] += ((zr[k] - ex[k]) - m_ph[a, k, p]) / n_ph[a, k, p]
        for k, gc, r in acc:                                                       # update AFTER scoring session t
            A[k] += np.outer(gc, gc); bv[k] += gc * r
    z_adapt = run_v11(sim)["zbar"]
    return {"z_ref": z_ref, "z_phase": z_ph, "z_adapt": z_adapt, "explained": expl, "explained_load": expl_load,
            "completeness": comp, "withheld": withheld, "cap": capv if cap else np.full((N, 2), 3, int),
            "n_pre": n_pre, "beta": betas, "sig": sig, "zr_k": zr_arr, "ex_k": ex_arr, "dl_k": dl_arr}
