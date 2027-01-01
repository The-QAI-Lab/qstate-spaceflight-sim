"""Run estimators over scenarios and seeds and score them (scoring.py). ALL OUTPUT IS SYNTHETIC.
Evaluation seeds are locked by config.check_seed unless P06_EVAL_UNLOCK=1 is set deliberately."""
import numpy as np
from config import make_config, scenario_class
from generator import generate
import registry as R
import scoring as S

DEV_H, DEV_L = 4.0, 1.0        # UNCALIBRATED placeholders until calibration (Amendment 6)


def score_one(sim, scen, est, run, tier, truth, scales=None):
    m = {"scenario": scen, "class": scenario_class(scen), "est": est, "seed": sim.seed}
    for dev, idx in run["indices"].items():
        m[f"corr_{dev}"] = S.pooled_corr(idx, truth[dev])
        m[f"wcorr_{dev}"] = S.within_person_corr(idx, truth[dev])
        if scales is not None and (est, dev) in scales:
            m[f"rmse_{dev}"] = S.scaled_rmse(idx, truth[dev], scales[(est, dev)])
    if "phase" in run["indices"]:
        m["corr_phase_adj"] = S.pooled_corr(run["indices"]["phase"], truth["phase_adj"])
    for name, lvl in (("note", 1), ("mon", 2), ("esc", 3)):
        m[f"rate_{name}"] = S.episodes_rate(tier, sim, lvl)
    if sim.illness_flag is not None and sim.illness_flag.any():
        m["rate_esc_unflagged"] = S.episodes_rate(tier, sim, 3, mask=sim.illness_flag)
    for name, lvl in (("mon", 2), ("esc", 3)):
        n, nd, dl = S.detection(sim, tier, lvl)
        m[f"n_decline"] = n; m[f"n_det_{name}"] = nd
        m[f"delay_{name}"] = float(np.median(dl)) if dl else np.nan
    return m


def evaluate(scenarios, seeds, ests, params=None, scales=None):
    """params: {est: (h, L)}; default placeholders. Returns a list of per-(scenario, estimator, seed) records."""
    params = params or {}
    out = []
    for scen in scenarios:
        for sd in seeds:
            sim = generate(make_config(scen), sd)                 # raises PermissionError for locked eval seeds
            flag = sim.illness_flag if sim.illness_flag.any() else None
            truth = S.truths(sim)
            for est in ests:
                run = R.run_estimator(est, sim, flag)
                h, L = params.get(est, (DEV_H, DEV_L))
                tier = R.tiers_for(run, flag, h, L)
                out.append(score_one(sim, scen, est, run, tier, truth, scales))
    return out


def calibrate_scales(scenarios, seeds, ests):
    """One scale factor per estimator and deviation type, from DEVELOPMENT seeds only."""
    acc = {}
    for scen in scenarios:
        for sd in seeds:
            sim = generate(make_config(scen), sd)
            assert sd not in range(5000, 5200), "scale calibration must use development seeds"
            flag = sim.illness_flag if sim.illness_flag.any() else None
            truth = S.truths(sim)
            for est in ests:
                run = R.run_estimator(est, sim, flag)
                for dev, idx in run["indices"].items():
                    acc.setdefault((est, dev), ([], []))
                    acc[(est, dev)][0].append(idx); acc[(est, dev)][1].append(truth[dev])
    return {k: S.scale_factor(*v) for k, v in acc.items()}


def median_table(records, metric, scenarios, ests):
    tab = {}
    for scen in scenarios:
        for est in ests:
            v = [r[metric] for r in records if r["scenario"] == scen and r["est"] == est and metric in r]
            tab[(scen, est)] = float(np.nanmedian(v)) if v and np.isfinite(v).any() else np.nan
    return tab
