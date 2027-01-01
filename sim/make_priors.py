"""Population priors for v2.0 (assumption 1 in qaim_v2_0_definition.md). SYNTHETIC.
Estimated ONCE from DEVELOPMENT seeds 1000-1049 on the benign scenario, then frozen in priors_dev.json.
Never uses evaluation seeds. Prior spread sigma0[k]; prior phase offsets delta[k][phase] in units of the
person's own preflight sample SD (phase mean minus person's preflight mean)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from config import make_config, DEV_SEEDS, PHASES
from generator import generate
from estimators import available

K = 6; P = len(PHASES)
s_pre_all = [[] for _ in range(K)]; dz = [[[] for _ in range(P)] for _ in range(K)]
for seed in DEV_SEEDS:
    sim = generate(make_config("s1_benign"), seed); av = available(sim)
    for a in range(sim.y.shape[0]):
        for k in range(K):
            pre = (sim.phase == 0) & av[a][:, k]
            v = sim.y[a][pre, k]
            if len(v) < 8:
                continue
            m, s = v.mean(), v.std(ddof=1); s_pre_all[k].append(s)
            for p in range(1, P):
                sel = (sim.phase == p) & av[a][:, k]
                if sel.any():
                    dz[k][p].append(((sim.y[a][sel, k] - m) / s).mean())
out = {"SYNTHETIC": True, "source": "development seeds 1000-1049, scenario s1_benign",
       "sigma0": [float(np.mean(x)) for x in s_pre_all],
       "delta": [[0.0] + [float(np.mean(dz[k][p])) for p in range(1, P)] for k in range(K)],
       "n_people": int(len(s_pre_all[0]))}
from qaim_v2b import exposure_features
J = 5
for tag, c5 in (("c5", True), ("lag0", False)):
    gs = [[[] for _ in range(P)] for _ in range(J)]
    for seed in DEV_SEEDS:
        sim = generate(make_config("s1_benign"), seed); g = exposure_features(sim, c5=c5)
        for p in range(P):
            sel = sim.phase == p
            for j in range(J):
                gs[j][p].append(g[:, sel, j].ravel())
    gm = np.array([[np.concatenate(gs[j][p]).mean() for p in range(P)] for j in range(J)])
    gsd = np.array([np.sqrt(np.mean([np.concatenate(gs[j][p]).var() for p in range(1, P)])) for j in range(J)])
    out["g_mean_" + tag] = gm.tolist(); out["g_sd_" + tag] = np.maximum(gsd, 1e-6).tolist()
# ---- rung C priors: measurement noise R, state process noise Q, initial state variance, practice curve ----
def _moments(v):
    v = v - v.mean(); n = len(v)
    return (v @ v) / n, (v[1:] @ v[:-1]) / n, (v[2:] @ v[:-2]) / n
g0 = [[] for _ in range(K)]
curve = [[[] for _ in range(20)] for _ in range(K)]
for seed in DEV_SEEDS:
    sim = generate(make_config("s1_benign"), seed); av = available(sim)
    for a in range(sim.y.shape[0]):
        for k in range(K):
            if av[a][:20, k].all():
                v = sim.y[a][:20, k]; v = v[10:] - v[10:].mean()
                g0[k].append(float(v @ v / len(v)))
# Learning-curve prior from a DEVELOPMENT practice-only cohort (no exposure effects, no adaptation; standard practice
# amplitude): the benign scenario's lag-kernel warm-up makes early preflight sessions look better and hides the
# practice curve. Assumption: a controlled practice study of this kind exists as prior data.
for seed in DEV_SEEDS:
    sim = generate(make_config("s7_practice_only", practice_amp=4.0), seed); av = available(sim)
    for a in range(sim.y.shape[0]):
        for k in range(K):
            if av[a][:20, k].all():
                v = sim.y[a][:20, k]; plateau = v[12:20].mean()
                for n in range(20):
                    curve[k][n].append((v[n] - plateau) / out["sigma0"][k])
tot = np.array([np.mean(g0[k]) for k in range(K)]) / np.array(out["sigma0"]) ** 2
# Moment estimates of the state autocorrelation were unreliable (10-20 points per person), so Q and the noise
# fraction f are chosen on DEVELOPMENT seeds by one-step predictive log-likelihood of a random-walk filter.
from qaim_v2c import kf_loglik
doms = [range(0, 3), range(3, 6)]
U = [[] for _ in range(2)]
for seed in DEV_SEEDS[:25]:
    sim = generate(make_config("s1_benign"), seed); av = available(sim)
    for a in range(sim.y.shape[0]):
        for d, idx in enumerate(doms):
            idx = list(idx)
            v = sim.y[a][10:20][:, idx]; ok = av[a][10:20][:, idx]
            if not ok.any():
                continue
            mu = np.array([v[ok[:, j], j].mean() for j in range(3)])
            U[d].append(((v - mu) / np.array(out["sigma0"])[idx], ok))
best = {}
for d in range(2):
    for f in (0.3, 0.5, 0.7, 0.9):
        for q in (0.05, 0.1, 0.2, 0.4, 0.8):
            R = f * tot[list(doms[d])]; P0 = (1 - f) * tot[list(doms[d])].mean()
            ll = sum(kf_loglik(u, ok, R, q, P0) for u, ok in U[d])
            if d not in best or ll > best[d][0]:
                best[d] = (ll, f, q)
out["R_z"] = [float(best[0 if k < 3 else 1][1] * tot[k]) for k in range(K)]
out["Q_domain"] = [float(best[0][2]), float(best[1][2])]
out["P0_domain"] = [float((1 - best[d][1]) * tot[list(doms[d])].mean()) for d in range(2)]
out["rc_selection"] = {"noise_fraction": [best[0][1], best[1][1]], "Q": [best[0][2], best[1][2]],
                       "method": "grid on dev seeds 1000-1024, preflight sessions 10-19, predictive log-likelihood"}
out["practice_curve"] = [[float(np.mean(curve[k][n])) for n in range(20)] for k in range(K)]
out["n_people_curve"] = int(len(g0[0]))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "priors_dev.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
