"""Amendment 18 (post hoc): E4 alone on an extended Escalate grid, combined with R007. Development seeds only. SYNTHETIC.
Run: python -I sim/diagnose_e4_ext.py --amendment 18 --reason "..."  -> runs/<id>/diagnosis_curves.json, e4_matched_budget.md"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from multiprocessing import get_context
from config import SCENARIOS, DEV_SEEDS, make_config
import runlog
import diagnose_fa as F
import diagnose_e4 as D

HERE = os.path.dirname(os.path.abspath(__file__))
GRID = [round(0.05 * i, 2) for i in range(1, 161)]          # 0.05 .. 8.00


def task(a):
    scen, sd = a
    import registry as R, scoring as S
    from generator import generate
    assert sd in DEV_SEEDS
    sim = generate(make_config(scen), sd); flag = sim.illness_flag if sim.illness_flag.any() else None
    run = R.run_estimator("E4", sim, flag); rows = []
    for L in GRID:
        tier = R.tiers_for(run, flag, F.H, L)
        n, nd, dl = S.detection(sim, tier, 3); tot, ne = F.mean_run_len(tier)
        rows.append([S.episodes_rate(tier, sim, 3), n, nd, float(np.median(dl)) if dl else float("nan"), tot, ne])
    return scen, rows


def main(a):
    rid = runlog.authorize(a.amendment, a.reason, "diagnose_e4_ext")
    d = os.path.join(HERE, "runs", rid); os.makedirs(d, exist_ok=False); code0 = runlog.code_hashes()
    scen = [s for s in SCENARIOS if s != "a7_illness_flag"]
    tasks = [(s, sd) for s in scen for sd in DEV_SEEDS]; acc = {}
    with get_context("spawn").Pool(7) as p:
        for s, rows in p.imap(task, tasks, chunksize=2):
            acc.setdefault(s, []).append(rows)
    old = json.load(open(os.path.join(HERE, "runs", "R007", "diagnosis_curves.json")))
    n0 = len(old["grid"])
    res = {"grid": GRID, "h_fixed": F.H, "seeds": old["seeds"], "classes": old["classes"], "curves": {}}
    for s in scen:
        A = np.array(acc[s], float)
        e4 = {"rate_esc": A[:, :, 0].mean(0).tolist(), "n_decl": A[:, :, 1].sum(0).tolist(), "n_det": A[:, :, 2].sum(0).tolist(),
              "median_delay": np.nanmedian(A[:, :, 3], axis=0).tolist(), "sessions_in_esc": A[:, :, 4].sum(0).tolist(), "episodes": A[:, :, 5].sum(0).tolist()}
        for k, v in old["curves"][s]["E4"].items():
            assert np.allclose(e4[k][:n0], v, equal_nan=True), ("E4 does not reproduce R007", s, k)
        pad = lambda v: v + [v[-1]] * (len(GRID) - n0)      # v1.1, v2C: held at the R007 top; their rates there are ~0, below every budget
        res["curves"][s] = {e: {k: pad(v) for k, v in old["curves"][s][e].items()} for e in ("v1.1", "v2C")}
        res["curves"][s]["E4"] = e4
    out = os.path.join(d, "diagnosis_curves.json"); json.dump(res, open(out, "w"), sort_keys=True)
    txt = D.summarize(res, rid).replace("(Amendment 17) — EXPLORATORY", "(Amendment 18, POST HOC) — EXPLORATORY")
    txt += "\nE4 reproduced R007 on the original grid. E4's lowest pooled benign rate on the extended grid: %.4f.\n" % min(
        np.mean([res["curves"][s]["E4"]["rate_esc"] for s in scen if res["classes"][s] == "benign"], axis=0))
    rep = os.path.join(d, "e4_matched_budget.md"); open(rep, "w").write(txt)
    if runlog.code_hashes() != code0: raise SystemExit("Code changed during the run; entry not written.")
    runlog.append_entry(rid, "diagnose_e4_ext", a.amendment, a.reason, "development 1000-1049", "extended-grid E4 table written",
                        {f"runs/{rid}/diagnosis_curves.json": runlog.sha(out), f"runs/{rid}/e4_matched_budget.md": runlog.sha(rep)},
                        notes="POST HOC, exploratory; no result changed.", exploratory=True, code=code0)
    print(txt); print("ledger entry", rid)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--amendment", type=int, required=True); ap.add_argument("--reason", required=True)
    main(ap.parse_args())
