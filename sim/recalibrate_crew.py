"""Secondary analysis (Amendment 15): recalibrate the Escalate level L per crew size on DEVELOPMENT seeds 1000-1049, with the
Amendment 13 rule (smallest L on the grid 0.25-3.00 whose pooled benign false-Escalate rate is at most 0.25 per person-month),
using the benign scenarios of the crew family (s1, s6) over the three crews of each size. h stays 4.0.
Run: python -I sim/recalibrate_crew.py --amendment 15 --reason "..."   (writes runs/<id>/calibrated_params_by_size.json)"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from multiprocessing import get_context
from config import CREW_INFO, DEV_SEEDS, make_config
import runlog

HERE = os.path.dirname(os.path.abspath(__file__))
ESTS = ["v1.0a", "v1.0b", "v1.1", "E4", "E5", "v2A", "v2B", "v2C", "v2C-noC3", "v2C-noC7"]
GRID = [round(0.25 + 0.05 * i, 2) for i in range(56)]
BENIGN_BASE = ["s1_benign", "s6_short_preflight"]
TARGET, H = 0.25, 4.0


def task(a):
    name, sd = a
    import registry as R, scoring as S
    from generator import generate
    assert sd in DEV_SEEDS
    sim = generate(make_config(name), sd); out = {}
    for e in ESTS:
        run = R.run_estimator(e, sim, None)
        out[e] = [S.episodes_rate(R.tiers_for(run, None, H, L), sim, 3) for L in GRID]
    return name, out


def main(a):
    rid = runlog.authorize(a.amendment, a.reason, "recalibrate_crew")
    d = os.path.join(HERE, "runs", rid); os.makedirs(d, exist_ok=True); code0 = runlog.code_hashes()
    names = [n for n, i in CREW_INFO.items() if i["base"] in BENIGN_BASE and i["gamma"] == 0.0]
    tasks = [(n, sd) for n in names for sd in DEV_SEEDS]
    acc = {}
    with get_context("spawn").Pool(7) as p:
        for k, (name, out) in enumerate(p.imap_unordered(task, tasks, chunksize=2)):
            info = CREW_INFO[name]
            for e, r in out.items(): acc.setdefault((info["size"], info["base"], e), []).append(r)
            if k % 100 == 0: print("recal", k, "/", len(tasks), flush=True)
    res = {"target": TARGET, "h_fixed": H, "grid": GRID, "seeds": [DEV_SEEDS[0], DEV_SEEDS[-1]], "benign_base": BENIGN_BASE, "by_size": {}}
    for size in sorted({i["size"] for i in CREW_INFO.values()}):
        res["by_size"][str(size)] = {}
        for e in ESTS:
            curve = np.mean([np.mean(acc[(size, b, e)], axis=0) for b in BENIGN_BASE], axis=0)
            ok = [GRID[j] for j in range(len(GRID)) if curve[j] <= TARGET]
            L = ok[0] if ok else GRID[-1]; j = GRID.index(L)
            res["by_size"][str(size)][e] = {"L": L, "achieved_rate": float(curve[j]), "reached_target": bool(ok), "rate_at_L1": float(curve[GRID.index(1.0)])}
    out = os.path.join(d, "calibrated_params_by_size.json"); json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    if runlog.code_hashes() != code0: raise SystemExit("Code changed during the run; entry not written.")
    runlog.append_entry(rid, "recalibrate_crew", a.amendment, a.reason, "development 1000-1049", "L per estimator and crew size written",
                        {f"runs/{rid}/calibrated_params_by_size.json": runlog.sha(out)}, code=code0)
    print("ledger entry", rid)
    for size, v in res["by_size"].items():
        print(size, {e: (x["L"], round(x["achieved_rate"], 3)) for e, x in v.items() if e in ("v1.1", "v2C")})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--amendment", type=int, required=True); ap.add_argument("--reason", required=True)
    main(ap.parse_args())
