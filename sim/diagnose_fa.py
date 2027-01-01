"""Exploratory diagnosis of the false-Escalate result (Amendment 16). Development seeds 1000-1049 only. SYNTHETIC.
Run: python -I sim/diagnose_fa.py --amendment 16 --reason "..."  -> runs/<id>/diagnosis_curves.json"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from multiprocessing import get_context
from config import SCENARIOS, SCENARIO_CLASS, DEV_SEEDS, make_config
import runlog

HERE = os.path.dirname(os.path.abspath(__file__))
ESTS = ["v1.1", "v2A", "v2B", "v2C", "v2C-noC3", "v2C-noC7"]
GRID = [round(0.05 * i, 2) for i in range(1, 61)]          # 0.05 .. 3.00
H = 4.0


def mean_run_len(tier):
    on = tier >= 3; lens = []
    for a in range(on.shape[0]):
        n = 0
        for v in on[a]:
            if v: n += 1
            elif n: lens.append(n); n = 0
        if n: lens.append(n)
    return float(np.sum(lens)), len(lens)                     # total sessions in Escalate, number of episodes


def task(a):
    scen, sd = a
    import registry as R, scoring as S
    from generator import generate
    assert sd in DEV_SEEDS
    sim = generate(make_config(scen), sd); flag = sim.illness_flag if sim.illness_flag.any() else None
    out = {}
    for e in ESTS:
        run = R.run_estimator(e, sim, flag); rows = []
        for L in GRID:
            tier = R.tiers_for(run, flag, H, L)
            n, nd, dl = S.detection(sim, tier, 3); tot, ne = mean_run_len(tier)
            rows.append([S.episodes_rate(tier, sim, 3), n, nd, float(np.median(dl)) if dl else float("nan"), tot, ne])
        out[e] = rows
    return scen, out


def main(a):
    rid = runlog.authorize(a.amendment, a.reason, "diagnose_fa")
    d = os.path.join(HERE, "runs", rid); os.makedirs(d, exist_ok=True); code0 = runlog.code_hashes()
    scen = [s for s in SCENARIOS if s != "a7_illness_flag"]
    tasks = [(s, sd) for s in scen for sd in DEV_SEEDS]; acc = {}
    with get_context("spawn").Pool(7) as p:
        for k, (s, out) in enumerate(p.imap_unordered(task, tasks, chunksize=2)):
            for e, rows in out.items(): acc.setdefault((s, e), []).append(rows)
            if k % 50 == 0: print("diag", k, "/", len(tasks), flush=True)
    res = {"grid": GRID, "h_fixed": H, "seeds": [DEV_SEEDS[0], DEV_SEEDS[-1]], "classes": {s: SCENARIO_CLASS[s] for s in scen}, "curves": {}}
    for (s, e), lst in acc.items():
        A = np.array(lst, float)                              # [seeds, L, 6]
        res["curves"].setdefault(s, {})[e] = {"rate_esc": A[:, :, 0].mean(0).tolist(), "n_decl": A[:, :, 1].sum(0).tolist(),
            "n_det": A[:, :, 2].sum(0).tolist(), "median_delay": np.nanmedian(A[:, :, 3], axis=0).tolist(),
            "sessions_in_esc": A[:, :, 4].sum(0).tolist(), "episodes": A[:, :, 5].sum(0).tolist()}
    out = os.path.join(d, "diagnosis_curves.json"); json.dump(res, open(out, "w"), sort_keys=True)
    if runlog.code_hashes() != code0: raise SystemExit("Code changed during the run; entry not written.")
    runlog.append_entry(rid, "diagnose_fa", a.amendment, a.reason, "development 1000-1049", "diagnosis curves written",
                        {f"runs/{rid}/diagnosis_curves.json": runlog.sha(out)}, notes="Exploratory diagnosis; no result changed.", exploratory=True, code=code0)
    print("ledger entry", rid)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--amendment", type=int, required=True); ap.add_argument("--reason", required=True)
    main(ap.parse_args())
