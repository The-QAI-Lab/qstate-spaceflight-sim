"""Calibrate the Escalate level L per estimator on DEVELOPMENT seeds 1000-1049 (Amendment 13). SYNTHETIC.
Run: ~/.venvs/p06-sim/bin/python -I sim/calibrate.py  (writes calibrated_params.json)"""
import json, sys, os, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I removes the script directory from the path
import numpy as np
from config import make_config, SCENARIO_CLASS, DEV_SEEDS
from generator import generate
import registry as R, scoring as S

TARGET, H_FIXED = 0.25, 4.0
GRID = [round(0.25 + 0.05 * i, 2) for i in range(56)]          # 0.25 .. 3.00
BENIGN = [s for s, c in SCENARIO_CLASS.items() if c == "benign"]
SEEDS = list(DEV_SEEDS)


def main(ests=R.EST, seeds=SEEDS, out="calibrated_params.json"):
    assert all(s in DEV_SEEDS for s in seeds)
    rates = {e: {L: {s: [] for s in BENIGN} for L in GRID} for e in ests}
    t0 = time.time()
    for scen in BENIGN:
        for sd in seeds:
            sim = generate(make_config(scen), sd)
            for e in ests:
                run = R.run_estimator(e, sim, None)
                for L in GRID:
                    tier = R.tiers_for(run, None, H_FIXED, L)
                    rates[e][L][scen].append(S.episodes_rate(tier, sim, 3))
        print(scen, "done", round(time.time() - t0), "s", file=sys.stderr, flush=True)
    res = {"target": TARGET, "h_fixed": H_FIXED, "grid": GRID, "seeds": [seeds[0], seeds[-1]], "benign": BENIGN, "est": {}}
    for e in ests:
        curve = {L: float(np.mean([np.mean(rates[e][L][s]) for s in BENIGN])) for L in GRID}
        ok = [L for L in GRID if curve[L] <= TARGET]
        reached = bool(ok)
        L = ok[0] if ok else GRID[-1]
        res["est"][e] = {"L": L, "achieved_rate": curve[L], "reached_target": reached,
                         "rate_at_placeholder_L1": curve[1.0],
                         "per_scenario_at_L": {s: float(np.mean(rates[e][L][s])) for s in BENIGN},
                         "curve": {str(k): v for k, v in curve.items()}}
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    return res


if __name__ == "__main__":
    import argparse, runlog
    ap = argparse.ArgumentParser(); ap.add_argument("--amendment", type=int, required=True); ap.add_argument("--reason", required=True)
    a = ap.parse_args(); rid = runlog.authorize(a.amendment, a.reason, "calibrate")
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", rid); os.makedirs(d, exist_ok=True)
    code0 = runlog.code_hashes(); out = os.path.join(d, "calibrated_params.json")
    r = main(out=out)
    runlog.append_entry(rid, "calibrate", a.amendment, a.reason, "development 1000-1049", "L per estimator written",
                        {f"runs/{rid}/calibrated_params.json": runlog.sha(out)}, code=code0)
    for e, v in r["est"].items():
        print(f"{e:10s} L={v['L']:.2f} achieved={v['achieved_rate']:.3f} reached={v['reached_target']} rate@L1.0={v['rate_at_placeholder_L1']:.3f}")
